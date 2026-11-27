#pragma once
#include "control.hpp"
#include <algorithm>

namespace mp::io {
class OutputCallback {
public:
    static constexpr int rate = 48000;
    static constexpr int maxBlock = 4096;

    explicit OutputCallback(Controlled& session) : session(session) {}

    void start(bool formatMatches) noexcept {
        if (started.exchange(true) || !formatMatches) fault();
    }

    void fault() noexcept { failed.store(true); }
    bool active() const noexcept { return started.load() && !failed.load(); }

    void render(float* const* outputs, int channels, int frames) noexcept {
        if (channels != 2 || !outputs || !outputs[0] || !outputs[1] ||
            outputs[0] == outputs[1] || frames <= 0 || frames > maxBlock)
            fault();
        if (!active()) {
            if (outputs && frames > 0)
                for (int channel = 0; channel < channels; ++channel)
                    if (outputs[channel]) std::fill_n(outputs[channel], frames, 0.0f);
            return;
        }
        session.process(nullptr, 0, outputs[0], outputs[1], frames, rate);
    }

    void disconnectAfterQuiescence() noexcept {
        fault();
        session.disconnectAfterQuiescence();
    }

private:
    Controlled& session;
    std::atomic<bool> started{false};
    std::atomic<bool> failed{false};
};
}
