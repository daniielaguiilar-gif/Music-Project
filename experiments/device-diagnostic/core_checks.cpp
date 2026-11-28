#include "probe_core.hpp"
#include <cassert>
#include <iostream>
#include <limits>

int main() {
    ProbeCore p(8000, 1, 1, 2);
    std::vector<float> input(8001, 0.7f), a(8001, 1), b(a), c(a);
    const float* in[] = {nullptr, input.data()};
    float* out[] = {a.data(), b.data(), c.data()};
    p.process(in, 2, out, 3, 8001);
    assert(p.frames == 8000 && !p.failed);
    assert(std::all_of(a.begin(), a.end(), [](float v){return v == 0;}));
    assert(std::all_of(b.begin(), b.end(), [](float v){return v == 0;}));
    assert(std::all_of(c.begin(), c.end(), [](float v){return std::abs(v) <= 0.031623f;}));
    assert(c.front() == 0 && c[7999] == 0 && c.back() == 0);
    assert(std::any_of(c.begin(), c.end(), [](float v){return v > 0.02f;}));
    assert(p.inputAfterStop()[7999] == 0.7f);
    std::cout << "PASS selected channels, bounded level, ramp, capture, end padding\n";
    p.process(in, 2, out, 3, 128);
    assert(std::all_of(c.begin(), c.begin()+128, [](float v){return v == 0;}));
    std::cout << "PASS completed probe remains silent\n";
    ProbeCore bad(8000, 1, 1, 2);
    bad.process(in, 1, out, 3, 128);
    assert(bad.failed && bad.frames == 0 && c[0] == 0);
    std::cout << "PASS missing input fails closed\n";
    ProbeCore nan(8000, 1, 1, 2);
    input[10] = std::numeric_limits<float>::quiet_NaN();
    nan.process(in, 2, out, 3, 128);
    assert(nan.failed && nan.frames == 0);
    std::cout << "PASS invalid input aborts block\n";
    ProbeCore off(8000, 1, -1, 0);
    off.fail(); off.process(nullptr, 0, out, 3, 128);
    assert(off.frames == 0 && a[0] == 0);
    std::cout << "PASS fault remains muted\n";
    ProbeCore capture(8000, 1, 0, -1);
    const float* one[] = {a.data()};
    a[0] = 0.5f; capture.process(one, 1, out, 3, 1);
    assert(capture.frames == 1 && capture.inputAfterStop()[0] == 0.5f && a[0] == 0);
    std::cout << "PASS capture-only and alias safety\n";
    try { ProbeCore invalid(8000, 1, -1, -1); assert(false); } catch (const std::invalid_argument&) {}
    std::cout << "PASS invalid settings rejected\n";
}
