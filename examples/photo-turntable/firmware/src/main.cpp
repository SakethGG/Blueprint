// Photo turntable: turns slowly for video, or stops at equal angles and fires a camera.
// The logic is in turntable.h. This file joins it to the motor, the knob, the display and the camera.
#include <Arduino.h>
#include <FastAccelStepper.h>
#include <TMCStepper.h>
#include <U8g2lib.h>
#include <Wire.h>

#include "pins.h"
#include "turntable.h"

using namespace turntable;

// ---- the numbers that belong to this hardware ----------------------------------------------------------------------

constexpr float R_SENSE = 0.5f;          // R10 and R11. The driver can't pass 0.44 A RMS, whatever this file asks for
constexpr uint16_t MOTOR_MA = 350;       // RMS, for a 1.7 A motor; the driver's step below is 345. A jam then pulls 14 N on
                                         // the motor's shaft, half of what it may carry
constexpr float HOLD = 0.6f;             // of that, standing still
constexpr uint8_t DRIVER_ADDRESS = 0;    // MS1 and MS2 are tied to ground
constexpr uint8_t DISPLAY_ADDRESS = 0x3C;
constexpr uint32_t I2C_HZ = 400000;      // electronics.i2c_buses
constexpr uint32_t ACCELERATION = 800;   // steps/s²: one second to reach 5 rpm
constexpr uint32_t TUNE_MS = 150;        // how long the driver needs to measure the motor before it first turns
constexpr uint32_t REST_MS = 60000;      // standing still for this long switches the motor off and dims the display
constexpr uint8_t BRIGHT = 207, DIM = 20;  // of 255. An OLED wears where it's lit, and this one has no power switch
constexpr int COUNTS_PER_CLICK = 4;      // most EC11 encoders. If one step takes two clicks, yours gives 2
constexpr uint32_t LONG_PRESS_MS = 700, DEBOUNCE_MS = 15;

HardwareSerial &driverPort = Serial1;
TMC2209Stepper driver(&driverPort, R_SENSE, DRIVER_ADDRESS);
FastAccelStepperEngine engine;
FastAccelStepper *motor = nullptr;
U8G2_SSD1306_128X64_NONAME_F_HW_I2C display(U8G2_R0, U8X8_PIN_NONE);

Controls controls;
PhotoRun photos;
bool displayFound = false, driverFound = false, driverFault = false;
int32_t turnStart = 0;                   // where this photo run began
uint32_t stoodStillSince = 0;
bool motorIsOn = false, resting = false;

// ---- the knob: read in an interrupt, so a slow display never loses a click --------------------------------------------

volatile int32_t knobCounts = 0;

void IRAM_ATTR onKnob() {
    // Which way each change of A and B goes. A bounce adds and takes away the same step, so it cancels out
    static const int8_t WAY[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
    static uint8_t seen = 0b1111;
    seen = ((seen << 2) | (digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B)) & 0b1111;
    knobCounts = knobCounts + WAY[seen];
}

int knobClicks() {
    static int32_t used = 0;
    const int clicks = (knobCounts - used) / COUNTS_PER_CLICK;
    used += clicks * COUNTS_PER_CLICK;
    return clicks;
}

enum class Press : uint8_t { None, Short, Long };

Press knobPress(uint32_t now) {
    static bool down = false, told = false;
    static uint32_t changed = 0;
    const bool is = digitalRead(PIN_ENC_SW) == LOW;
    if (is != down && now - changed > DEBOUNCE_MS) {
        down = is;
        changed = now;
        if (down) told = false;
        else if (!told) return Press::Short;
    }
    if (down && !told && now - changed > LONG_PRESS_MS) { told = true; return Press::Long; }
    return Press::None;
}

// ---- the motor -----------------------------------------------------------------------------------------------------

void setUpDriver() {
    driver.begin();
    driver.toff(4);                      // turns the power stage on
    driver.I_scale_analog(false);        // the current comes from R_SENSE, and VREF stays open
    driver.rms_current(MOTOR_MA, HOLD);
    driver.mstep_reg_select(true);       // microsteps from here, not from the MS pins, which are the address
    driver.microsteps(MICROSTEPS);
    driver.intpol(true);                 // smooths each microstep into 256ths
    driver.en_spreadCycle(false);        // StealthChop: silent, for video with sound
    driver.pwm_autoscale(true);
    driver.blank_time(16);               // these two set the least current it can hold: 0.25 A RMS with this motor's 1.5 ohms
    driver.pwm_freq(0);                  // 23 kHz. At its usual 35 kHz that would be 0.38 A, over MOTOR_MA (LOAD-14)
    driver.TPOWERDOWN(20);
}

// The driver measures the coils while the motor stands still at full current, and sets itself by them (its datasheet, 6.1).
// One step brings the full current, and then it's left in peace. It all happens before the first position is taken
void motorOn() {
    if (motorIsOn) return;
    motor->enableOutputs();
    motor->forwardStep(true);
    delay(TUNE_MS);
    motorIsOn = true;
}

void motorOff() {
    motor->disableOutputs();
    motorIsOn = false;
}

void turnSteadily() {
    motorOn();
    motor->setSpeedInMilliHz(milliHz(controls.speed));
    motor->setAcceleration(ACCELERATION);
    motor->runForward();
    motor->applySpeedAcceleration();
}

void goTo(int32_t position) {
    motorOn();
    motor->setSpeedInMilliHz(milliHz(PHOTO_SPEED));
    motor->setAcceleration(ACCELERATION);
    motor->moveTo(position);
}

void stopEverything() {
    motor->stopMove();
    photos.cancel();
    controls.running = false;
}

// ---- the display ---------------------------------------------------------------------------------------------------

void centred(int y, const char *text) { display.drawStr((128 - display.getStrWidth(text)) / 2, y, text); }

void draw() {
    if (!displayFound) return;
    char big[32], small[32];
    if (driverFault) {
        snprintf(big, sizeof big, "Stopped");
        snprintf(small, sizeof small, "driver fault: unplug it");
    } else if (controls.mode == Mode::Video) {
        snprintf(big, sizeof big, "%d.%d rpm", controls.speed / 10, controls.speed % 10);
        snprintf(small, sizeof small, controls.running ? "press: stop" : "press: start");
    } else {
        snprintf(big, sizeof big, photos.active() ? "%d / %d" : "%d stops", photos.active() ? photos.photos : controls.stops(), controls.stops());
        snprintf(small, sizeof small, photos.active() ? "press: stop" : photos.step == PhotoRun::Step::Done ? "done. press: again" : "press: start");
    }
    display.clearBuffer();
    display.setFont(u8g2_font_6x12_tf);
    centred(11, controls.mode == Mode::Video ? "VIDEO" : "PHOTO");
    display.drawHLine(0, 15, 128);
    display.setFont(u8g2_font_logisoso18_tr);
    centred(42, big);
    display.setFont(u8g2_font_6x12_tf);
    centred(61, small);
    display.sendBuffer();
}

void wake() {
    stoodStillSince = millis();
    if (resting && displayFound) display.setContrast(BRIGHT);
    resting = false;
}

void rest() {
    motorOff();
    if (displayFound) display.setContrast(DIM);
    resting = true;
}

// ---- self-test (FW-4): run at every power-on, and in full while the knob is held down ----------------------------------

bool report(const char *what, bool ok) {
    static int line = 0;
    Serial.printf("%-22s %s\n", what, ok ? "PASS" : "FAIL");
    if (displayFound) {
        display.setFont(u8g2_font_6x12_tf);
        display.drawStr(0, 11 + 12 * line, what);
        display.drawStr(104, 11 + 12 * line, ok ? "ok" : "FAIL");
        display.sendBuffer();
        line = (line + 1) % 5;
    }
    return ok;
}

bool jogMotor() {
    const int32_t from = motor->getCurrentPosition();
    for (const int32_t to : {from + STEPS_PER_TURN / 12, from}) {  // 30 degrees and back
        goTo(to);
        while (motor->isRunning()) delay(5);
    }
    return motor->getCurrentPosition() == from && digitalRead(PIN_DRV_DIAG) == LOW;
}

bool selfTest(bool full) {
    Wire.beginTransmission(DISPLAY_ADDRESS);
    displayFound = Wire.endTransmission() == 0;
    if (displayFound) {
        display.setBusClock(I2C_HZ);
        display.begin();
        display.clearBuffer();
    }
    Serial.println("\nPhoto turntable self-test");
    bool ok = report("Display", displayFound);
    driverFound = driver.test_connection() == 0 && driver.version() == 0x21;
    ok &= report("Motor driver", driverFound);
    ok &= report("Knob at rest", full || digitalRead(PIN_ENC_SW) == HIGH);
    if (full) {
        ok &= report("Motor, 30 deg", driverFound && jogMotor());
        digitalWrite(PIN_CAM_FOCUS, HIGH); delay(PhotoRun::FOCUS_MS);
        digitalWrite(PIN_CAM_SHUTTER, HIGH); delay(PhotoRun::SHOOT_MS);
        digitalWrite(PIN_CAM_SHUTTER, LOW); digitalWrite(PIN_CAM_FOCUS, LOW);
        report("Camera fired: look", true);
    }
    Serial.println(ok ? "SELF-TEST PASSED" : "SELF-TEST FAILED");
    delay(ok && !full ? 1200 : 5000);
    return ok;
}

// ---- start, and the loop -------------------------------------------------------------------------------------------

void setup() {
    pinMode(PIN_CAM_FOCUS, OUTPUT);      // both contacts open before anything else runs
    pinMode(PIN_CAM_SHUTTER, OUTPUT);
    digitalWrite(PIN_CAM_FOCUS, LOW);
    digitalWrite(PIN_CAM_SHUTTER, LOW);
    pinMode(PIN_LED_STATUS, OUTPUT);
    digitalWrite(PIN_LED_STATUS, HIGH);
    pinMode(PIN_ENC_A, INPUT);           // the board has their pull-ups and filters
    pinMode(PIN_ENC_B, INPUT);
    pinMode(PIN_ENC_SW, INPUT);
    pinMode(PIN_DRV_DIAG, INPUT);

    Serial.begin(115200);
    Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, I2C_HZ);
    driverPort.begin(115200, SERIAL_8N1, PIN_DRV_RX, PIN_DRV_TX);
    setUpDriver();

    engine.init();
    motor = engine.stepperConnectToPin(PIN_STEP);
    if (motor == nullptr) {              // only if the pin map ever moves STEP to a pin that can't do it
        Serial.println("No step generator on this pin");
        for (;;) delay(1000);
    }
    motor->setDirectionPin(PIN_DIR);
    motor->setEnablePin(PIN_DRV_EN, true);  // low is on
    motor->setAutoEnable(false);

    delay(300);                          // the display's supply settles, and the USB port appears
    const bool ok = selfTest(digitalRead(PIN_ENC_SW) == LOW);
    digitalWrite(PIN_LED_STATUS, ok ? HIGH : LOW);
    while (digitalRead(PIN_ENC_SW) == LOW) delay(10);  // the press that asked for the full test isn't a command

    attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), onKnob, CHANGE);
    attachInterrupt(digitalPinToInterrupt(PIN_ENC_B), onKnob, CHANGE);
    stoodStillSince = millis();
    draw();
}

void loop() {
    const uint32_t now = millis();
    bool changed = false;

    if (const int clicks = knobClicks()) {
        controls.turn(clicks);
        if (controls.running && controls.mode == Mode::Video) turnSteadily();
        changed = true;
    }

    switch (knobPress(now)) {
        case Press::None: break;
        case Press::Long: controls.hold(); changed = true; break;
        case Press::Short:
            changed = true;
            if (driverFault || !driverFound) break;  // nothing moves with a driver that doesn't answer
            controls.press();
            if (!controls.running) stopEverything();
            else if (controls.mode == Mode::Video) turnSteadily();
            else { motorOn(); turnStart = motor->getCurrentPosition(); photos.start(controls.stops(), now); }
            break;
    }

    if (photos.active()) {
        const PhotoRun::Step before = photos.step;
        if (photos.update(now, !motor->isRunning())) goTo(turnStart + photos.target());
        changed |= photos.step != before;
        if (photos.step == PhotoRun::Step::Done) controls.running = false;
    }
    digitalWrite(PIN_CAM_FOCUS, photos.focus());
    digitalWrite(PIN_CAM_SHUTTER, photos.shutter());

    // The driver raises DIAG when it's too hot or a coil is shorted. It switches itself off; this says so
    if (controls.running && digitalRead(PIN_DRV_DIAG) == HIGH && !driverFault) {
        driverFault = true;
        stopEverything();
        motorOff();
        Serial.println("Motor driver fault");
        changed = true;
    }

    if (changed || controls.running || motor->isRunning()) wake();
    else if (!resting && now - stoodStillSince > REST_MS) rest();

    if (changed) draw();
}
