#include "output_callback.hpp"
#include <array>
#include <cassert>

using namespace mp::io;

int main() {
    const auto makeSession = [] {
        return mp::Session{48000, "generated", {{"source", {.125f, .25f, .5f, .75f}}},
                           {{0, 0, 4, 0, 1.f, .5f}}};
    };
    Controlled core(makeSession(), 0, 8, OutputCallback::maxBlock);
    OutputCallback callback(core);
    std::array<float, 4> left{}, right{};
    float* stereo[]{left.data(), right.data()};
    callback.start(true);
    assert(callback.active() && callback.framesReceived() == 0);
    assert(core.submit({Action::seek, 1}));
    assert(core.submit({Action::play}));
    callback.render(stereo, 2, 2);
    assert(callback.framesReceived() == 2);
    assert(left[0] == .25f && left[1] == .5f);
    assert(right[0] == .125f && right[1] == .25f);
    Status status;
    assert(core.read(status) && status.playing && status.position == 3);

    assert(core.submit({Action::stop}));
    callback.render(stereo, 2, 2);
    assert(!core.stopPending() && core.read(status) && !status.playing && status.position == 0);
    assert(left[0] == 0.f && right[0] == 0.f);

    assert(core.submit({Action::play}));
    callback.render(stereo, 2, 2);
    callback.fault();
    callback.render(stereo, 2, 2);
    assert(!callback.active() && left[0] == 0.f && right[1] == 0.f);
    callback.disconnectAfterQuiescence();
    assert(core.read(status) && status.failed && !status.playing && status.position == 2);
    assert(!core.submit({Action::play}));

    Controlled invalidCore(makeSession(), 0, 8, OutputCallback::maxBlock);
    OutputCallback invalid(invalidCore);
    invalid.start(false);
    invalid.render(stereo, 2, 2);
    assert(!invalid.active() && left[0] == 0.f && right[0] == 0.f);
    OutputCallback lostChannel(invalidCore);
    lostChannel.start(true);
    float* incomplete[]{left.data(), nullptr};
    left.fill(1.f);
    lostChannel.render(incomplete, 2, 4);
    assert(!lostChannel.active() && left[0] == 0.f && left[3] == 0.f);
    OutputCallback restarted(invalidCore);
    restarted.start(true);
    restarted.start(true);
    assert(!restarted.active());

    Controlled duplex(makeSession(), 0, 8, OutputCallback::maxBlock);
    OutputCallback input(duplex, true);
    input.start(true);
    const float samples[]{.25f, -.5f};
    const float* channels[]{samples};
    assert(duplex.submit({Action::record}));
    input.render(stereo, 2, 2, channels, 1);
    assert(left[0] == 0.f && right[1] == 0.f);
    std::array<float, 4> published{};
    assert(duplex.copyPublished(published.data(), 0, published.size()) == 2);
    assert(published[0] == .25f && published[1] == -.5f);
    assert(duplex.copyPublished(published.data(), 1, 1) == 1 && published[0] == -.5f);
    assert(duplex.copyPublished(published.data(), 2, 1) == 0);
    input.render(stereo, 2, 2);
    assert(!input.active());
    input.disconnectAfterQuiescence();
    assert(duplex.read(status) && status.take == Take::interrupted && status.captured == 2);

}
