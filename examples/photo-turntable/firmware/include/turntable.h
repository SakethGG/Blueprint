// What the turntable does, with no hardware in it: angles, speeds, what the knob means and the order of a photo run.
// test/logic_test.cpp runs it on a computer.
#pragma once
#include <stdint.h>

namespace turntable {

// ---- angles and speeds -------------------------------------------------------------------------------------------

constexpr int32_t MOTOR_STEPS = 200;  // full steps in one turn of the motor
constexpr int32_t MICROSTEPS = 16;    // the driver smooths each one into 256ths by itself
constexpr int32_t BELT_RATIO = 3;     // 60 teeth on the spindle, 20 on the motor
constexpr int32_t STEPS_PER_TURN = MOTOR_STEPS * MICROSTEPS * BELT_RATIO;  // 9600 for one turn of the platter

// Speeds are tenths of a rpm, so the display and the motor always agree (F1)
constexpr int SPEED_MIN = 5, SPEED_MAX = 50, SPEED_START = 20, PHOTO_SPEED = 40;

constexpr uint32_t milliHz(int tenths) { return static_cast<uint32_t>(tenths) * STEPS_PER_TURN * 1000 / 600; }

// Where stop number `stop` is. Each one is rounded from the start, not from the one before, so the errors never add up
// and the last one is exactly one turn (F5)
constexpr int32_t stopPosition(int stop, int stops) { return (STEPS_PER_TURN * stop + stops / 2) / stops; }

// ---- the knob ----------------------------------------------------------------------------------------------------

enum class Mode : uint8_t { Video, Photo };

constexpr int STOPS[] = {12, 24, 36};  // F4
constexpr int STOP_CHOICES = 3;

struct Controls {
    Mode mode = Mode::Video;
    bool running = false;
    int speed = SPEED_START;
    int choice = 1;

    int stops() const { return STOPS[choice]; }

    // Turning it changes the speed at any time, and the number of stops only while nothing moves
    void turn(int clicks) {
        if (mode == Mode::Video) speed = clamp(speed + clicks, SPEED_MIN, SPEED_MAX);
        else if (!running) choice = clamp(choice + clicks, 0, STOP_CHOICES - 1);
    }
    void press() { running = !running; }                    // starts and stops
    void hold() {                                           // the other mode, but never while it moves
        if (!running) mode = mode == Mode::Video ? Mode::Photo : Mode::Video;
    }
    static int clamp(int v, int low, int high) { return v < low ? low : v > high ? high : v; }
};

// ---- a photo run: settle, focus, shoot, save, move on (F4) ---------------------------------------------------------

struct PhotoRun {
    enum class Step : uint8_t { Idle, Settle, Focus, Shoot, Save, Move, Done };

    static constexpr uint32_t SETTLE_MS = 600;  // the object stops swaying
    static constexpr uint32_t FOCUS_MS = 400;   // the camera finds focus with its button half pressed
    static constexpr uint32_t SHOOT_MS = 200;
    static constexpr uint32_t SAVE_MS = 900;    // longer than the exposure: nothing may move before it ends

    Step step = Step::Idle;
    int stop = 0, stops = 0, photos = 0;
    uint32_t since = 0;

    void start(int count, uint32_t now) { stops = count; stop = photos = 0; go(Step::Settle, now); }
    void cancel() { step = Step::Idle; }
    bool active() const { return step != Step::Idle && step != Step::Done; }

    // The camera's two contacts. The shutter only closes with the focus held, as a finger does it
    bool focus() const { return step == Step::Focus || step == Step::Shoot; }
    bool shutter() const { return step == Step::Shoot; }
    int32_t target() const { return stopPosition(stop, stops); }

    // Call it often. True when the motor has to go to target()
    bool update(uint32_t now, bool arrived) {
        const uint32_t waited = now - since;
        switch (step) {
            case Step::Settle: if (waited >= SETTLE_MS) go(Step::Focus, now); break;
            case Step::Focus: if (waited >= FOCUS_MS) { go(Step::Shoot, now); photos++; } break;
            case Step::Shoot: if (waited >= SHOOT_MS) go(Step::Save, now); break;
            case Step::Save:
                if (waited >= SAVE_MS) { stop++; go(Step::Move, now); return true; }
                break;
            case Step::Move: if (arrived) go(stop == stops ? Step::Done : Step::Settle, now); break;
            case Step::Idle:
            case Step::Done: break;
        }
        return false;
    }

private:
    void go(Step next, uint32_t now) { step = next; since = now; }
};

}  // namespace turntable
