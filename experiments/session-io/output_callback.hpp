#pragma once
#include "control.hpp"
#include <algorithm>

namespace mp::io {
class OutputCallback {
public:
    static constexpr int maxBlock = 4096;

    explicit OutputCallback(Controlled& session, bool capture = false)
        : session(session), capture(capture) {}

    void start(bool formatMatches) noexcept {
        if (started.exchange(true) || !formatMatches) fault();
    }

    void fault() noexcept { failed.store(true); }
    bool active() const noexcept { return started.load() && !failed.load(); }

    int framesReceived() const noexcept { return framesPerCallback.load(std::memory_order_relaxed); }

    void render(float* const* outputs, int channels, int frames,
                const float* const* inputs = nullptr, int inputCount = 0) noexcept {
        if (channels != 2 || !outputs || !outputs[0] || !outputs[1] ||
            outputs[0] == outputs[1] || frames <= 0 || frames > maxBlock ||
            (capture && (inputCount != 1 || !inputs || !inputs[0])))
            fault();
        if (!active()) {
            if (outputs && frames > 0)
                for (int channel = 0; channel < channels; ++channel)
                    if (outputs[channel]) std::fill_n(outputs[channel], frames, 0.0f);
            return;
        }
        framesPerCallback.store(frames, std::memory_order_relaxed);
        session.process(capture ? inputs : nullptr, capture ? 1 : 0, outputs[0], outputs[1], frames, session.sampleRate());
    }

    void disconnectAfterQuiescence() noexcept {
        fault();
        session.disconnectAfterQuiescence();
    }

private:
    Controlled& session;
    const bool capture;
    std::atomic<int> framesPerCallback{0};
    std::atomic<bool> started{false};
    std::atomic<bool> failed{false};
};
}
