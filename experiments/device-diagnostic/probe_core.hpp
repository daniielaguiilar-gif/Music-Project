#pragma once
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <vector>

// One selected input/output, no live monitoring. Control thread reads samples only after stop.
class ProbeCore {
public:
    ProbeCore(int rate, int seconds, int input, int output)
        : inIndex(input), outIndex(output), length(validate(rate, seconds, input, output)),
          tone(output < 0 ? 0 : length), captured(input < 0 ? 0 : length) {
        const auto ramp = std::max(1, rate / 100);
        for (std::size_t i = 0; i < tone.size(); ++i) {
            const auto edge = std::min({i, tone.size() - 1 - i, std::size_t(ramp)});
            tone[i] = float(0.0316227766 * double(edge) / ramp * std::sin(6.283185307179586 * 440.0 * i / rate));
        }
    }
    void fail() noexcept { failed.store(true); }
    void process(const float* const* in, int ni, float* const* out, int no, int n) noexcept {
        if (n < 0 || ni < 0 || no < 0 || (no && !out)) { fail(); return; }
        // Caller provides valid arrays and buffers. Capture first for possible in-place aliasing.
        auto count = std::min(std::size_t(n), length - cursor);
        bool ok = !failed.load();
        if (count && ok) {
            if ((inIndex >= 0 && (!in || inIndex >= ni || !in[inIndex])) ||
                (outIndex >= 0 && (outIndex >= no || !out[outIndex]))) { fail(); ok = false; }
            if (ok && inIndex >= 0) {
                for (std::size_t i = 0; i < count; ++i)
                    if (!std::isfinite(in[inIndex][i])) { fail(); ok = false; break; }
                if (ok) std::copy_n(in[inIndex], count, captured.data() + cursor);
            }
        }
        for (int c = 0; c < no; ++c) if (out[c]) std::fill_n(out[c], n, 0.0f);
        if (!ok || failed.load() || !count) return;
        if (outIndex >= 0) std::copy_n(tone.data() + cursor, count, out[outIndex]);
        cursor += count;
        frames.store(cursor);
    }
    const int inIndex, outIndex;
    const std::size_t length;
    std::atomic<bool> failed{false};
    std::atomic<std::size_t> frames{0};
    const std::vector<float>& inputAfterStop() const noexcept { return captured; }
private:
    std::vector<float> tone, captured;
    std::size_t cursor = 0;
    static std::size_t validate(int r, int s, int i, int o) {
        if (r < 8000 || r > 192000 || s < 1 || s > 30 || i < -1 || i > 63 || o < -1 || o > 63 || (i < 0 && o < 0))
            throw std::invalid_argument("invalid probe settings");
        return std::size_t(r) * s;
    }
};
