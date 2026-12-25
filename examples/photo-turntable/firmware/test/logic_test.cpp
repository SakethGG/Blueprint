// Runs the turntable's logic on a computer:  c++ -std=c++17 -Wall -Wextra -Iinclude test/logic_test.cpp -o /tmp/logic && /tmp/logic
#include <cstdio>
#include <cstdlib>

#include "turntable.h"
using namespace turntable;

static int checks = 0;
#define CHECK(x) do { checks++; if (!(x)) { std::printf("FAILED line %d: %s\n", __LINE__, #x); return 1; } } while (0)

int main() {
    // F1: 5 rpm is 800 steps a second, 0.5 rpm is 80
    CHECK(STEPS_PER_TURN == 9600);
    CHECK(milliHz(50) == 800000);
    CHECK(milliHz(5) == 80000);

    // F4, F5: every stop is within half a step of its angle, and the last one is exactly one turn
    for (int stops : STOPS) {
        CHECK(stopPosition(0, stops) == 0);
        CHECK(stopPosition(stops, stops) == STEPS_PER_TURN);
        for (int i = 0; i <= stops; i++) CHECK(std::abs(stopPosition(i, stops) - double(STEPS_PER_TURN) * i / stops) <= 0.5);
    }

    // F2: the knob keeps to its range, and only changes the stops or the mode while nothing moves
    Controls c;
    c.turn(1000); CHECK(c.speed == SPEED_MAX);
    c.turn(-1000); CHECK(c.speed == SPEED_MIN);
    c.press(); CHECK(c.running);
    c.hold(); CHECK(c.mode == Mode::Video);
    c.press(); c.hold(); CHECK(c.mode == Mode::Photo && c.stops() == 24);
    c.turn(5); CHECK(c.stops() == 36);
    c.press(); c.turn(-5); CHECK(c.stops() == 36);

    // F4: a whole run at each choice: one photo at each stop, the shutter only with focus held, nothing moves in between
    for (int stops : STOPS) {
        PhotoRun run; int32_t at = 0, goal = 0; int fired = 0; bool was = false;
        run.start(stops, 0);
        uint32_t t = 0;
        for (; run.active() && t < 1000000; t += 5) {
            if (run.update(t, at == goal)) goal = run.target();
            if (run.shutter()) { CHECK(run.focus()); CHECK(at == goal); CHECK(at == stopPosition(run.stop, stops)); }
            if (run.shutter() && !was) fired++;
            was = run.shutter();
            if (at < goal) at++;
        }
        CHECK(run.step == PhotoRun::Step::Done);
        CHECK(fired == stops && run.photos == stops);
        CHECK(at == STEPS_PER_TURN);
        std::printf("%d stops: %d photos, back at the start, %.0f s with a slow stand-in motor\n", stops, fired, t / 1000.0);
    }
    // time rolls over after 49 days, and a run goes on
    PhotoRun late; late.start(12, 0xFFFFFFF0u); late.update(0xFFFFFFF0u + PhotoRun::SETTLE_MS, true); CHECK(late.step == PhotoRun::Step::Focus);

    std::printf("%d checks passed\n", checks);
    return 0;
}
