// Dependency-free native callback experiment. Single-threaded synthetic driver only.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <iostream>

class AudioBoundary {
public:
    static constexpr int maxChannels = 32, maxFrames = 2048;
    enum class State { stopped, ready, fault };
    State state = State::stopped;
    int inputs = 0, outputs = 0, source = 0, destination = 0, capacity = 0;
    double rate = 0;
    float gain = 0;
    unsigned rejected = 0;

    // Control-plane only, with callback stopped and no concurrent access.
    bool prepare(double r, int n, int in, int out, int src, int dst, float g) noexcept {
        state = State::stopped;
        if (!std::isfinite(r) || r <= 0 || n <= 0 || n > maxFrames ||
            in <= 0 || in > maxChannels || out <= 0 || out > maxChannels ||
            src < 0 || src >= in || dst < 0 || dst >= out ||
            !std::isfinite(g) || g < 0 || g > 0.25f) return false;
        rate = r; capacity = n; inputs = in; outputs = out;
        source = src; destination = dst; gain = g;
        state = State::ready;
        return true;
    }
    void disconnect() noexcept { state = State::fault; }
    // Caller owns valid non-overlapping output buffers of n frames; input may alias output.
    // No allocation, logging, locks, file I/O, or device calls in this function.
    bool process(const float* const* in, int ni, float* const* out, int no, int n) noexcept {
        if (!out || no < 0 || no > maxChannels || n < 0 || n > maxFrames) {
            ++rejected; state = State::fault; return false;
        }
        bool valid = state == State::ready && n <= capacity && ni == inputs && no == outputs &&
                     in && in[source] && out[destination];
        // Stage selected input before clearing outputs (possible in-place buffers).
        if (valid) for (int i = 0; i < n; ++i) {
            if (!std::isfinite(in[source][i])) { valid = false; break; }
            scratch[i] = std::clamp(in[source][i] * gain, -0.25f, 0.25f);
        }
        for (int c = 0; c < no; ++c) if (out[c]) std::fill_n(out[c], n, 0.0f);
        if (!valid) { ++rejected; state = State::fault; return false; }
        std::copy_n(scratch.data(), n, out[destination]);
        return true;
    }
private:
    std::array<float, maxFrames> scratch{};
};

int main() {
    AudioBoundary b;
    std::array<std::array<float, 128>, 12> input{};
    std::array<std::array<float, 128>, 10> output{};
    std::array<const float*, 12> in{};
    std::array<float*, 10> out{};
    for (int i = 0; i < 12; ++i) { input[i].fill(float(i+1)/16); in[i] = input[i].data(); }
    for (int i = 0; i < 10; ++i) { output[i].fill(1); out[i] = output[i].data(); }
    auto silent = [&] { for (auto& c : output) for (auto v : c) assert(v == 0); };
    assert(b.prepare(48000, 128, 12, 10, 11, 9, 0.25f));
    assert(b.process(in.data(), 12, out.data(), 10, 128));
    for (int c = 0; c < 10; ++c) for (auto v : output[c]) assert(v == (c == 9 ? 0.1875f : 0));
    std::cout << "PASS explicit 12-input/10-output routing\n";
    b.disconnect(); assert(!b.process(in.data(), 12, out.data(), 10, 128)); silent();
    std::cout << "PASS disconnect mutes output\n";
    assert(b.prepare(44100, 64, 12, 10, 0, 0, 0.25f));
    assert(!b.process(in.data(), 12, out.data(), 10, 128)); silent();
    std::cout << "PASS unexpected block size fails closed\n";
    assert(b.prepare(48000, 128, 12, 10, 0, 0, 0.25f));
    assert(!b.process(in.data(), 11, out.data(), 10, 128)); silent();
    std::cout << "PASS changed channel layout rejected\n";
    assert(!b.prepare(48000, 128, 12, 10, 12, 0, 0.25f));
    assert(!b.prepare(48000, 128, 12, 10, 0, 0, 1.0f));
    std::cout << "PASS invalid configuration rejected\n";
    assert(b.prepare(48000, 128, 12, 10, 0, 0, 0.25f));
    input[0][42] = NAN; assert(!b.process(in.data(), 12, out.data(), 10, 128)); silent();
    std::cout << "PASS nonfinite input mutes whole block\n";
    input[0].fill(2.0f); assert(b.prepare(48000, 128, 12, 10, 0, 0, 0.25f));
    assert(b.process(in.data(), 12, out.data(), 10, 128));
    for (auto v : output[0]) assert(v == 0.25f);
    std::cout << "PASS explicit reprepare and probe output clamp\n";
    in[0] = output[0].data(); assert(b.process(in.data(), 12, out.data(), 10, 128));
    for (auto v : output[0]) assert(v == 0.0625f);
    std::cout << "PASS in-place input alias\n";
}
