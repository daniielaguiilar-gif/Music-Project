#pragma once
#include "core.hpp"

namespace mp::io {
// Separate control plane for a single command producer and a single processing owner.
// Read status concurrently; destroy/copy only after the processing owner is quiescent.
struct Status {
    Frame position=0;
    std::size_t captured=0;
    unsigned rejected=0, discarded=0;
    Take take=Take::idle;
    bool playing=false, failed=false;
};
class Controlled {
    Core core;
    Commands queue;
    std::atomic<bool> stopping{false}, failed{false};
    std::atomic<std::uint64_t> generation{0};
    std::atomic<Frame> position{0};
    std::atomic<std::size_t> captured{0};
    std::atomic<unsigned> rejected{0}, discardedPublished{0};
    std::atomic<int> take{0};
    std::atomic<bool> playing{false};
    std::array<std::atomic<std::uint64_t>,16> meters{};
    std::array<std::atomic<float>,16> compressorGains{};
    static_assert(std::atomic<float>::is_always_lock_free);
    unsigned discarded=0;
    static_assert(std::atomic<std::uint64_t>::is_always_lock_free &&
                  std::atomic<Frame>::is_always_lock_free &&
                  std::atomic<std::size_t>::is_always_lock_free &&
                  std::atomic<int>::is_always_lock_free &&
                  std::atomic<bool>::is_always_lock_free);
    // All snapshot atomics use sequential consistency. Readers retry if a publication overlaps.
    void publish() noexcept {
        generation.fetch_add(1);
        position.store(core.position()); captured.store(core.capturedFrames());
        rejected.store(core.rejectedCommands()); discardedPublished.store(discarded);
        take.store(static_cast<int>(core.state())); playing.store(core.playing()); failed.store(core.failed());
        for (std::size_t i=0;i<core.trackCount();++i) {
            auto [input,output]=core.failed() ? std::pair<float,float>{} : core.peaks(i);
            auto encode=[](float v){return std::uint64_t(std::min(v,4095.f)*1000000.f);};
            compressorGains[i].store(core.failed() ? 1.f : core.compressorGain(i), std::memory_order_relaxed);
            meters[i].store((encode(input)<<32)|encode(output),std::memory_order_relaxed);
        }
        generation.fetch_add(1);
    }
    void discard(bool keepSettings) noexcept {
        Command c{};
        for(unsigned i=0;i<32&&queue.pop(c);++i) {
            if(keepSettings && (c.action==Action::effect || c.action==Action::mix)) core.configure(c);
            else ++discarded;
        }
    }
public:
    Controlled(Session s,int channel,std::size_t frames,std::size_t block):core(std::move(s),channel,frames,block) {publish();}
    // Stop bypasses the queue. Producer must wait for acknowledgement before submitting new work.
    bool submit(Command c) noexcept {
        if(c.action==Action::stop){stopping.store(true);return true;}
        if(stopping.load()||failed.load())return false;
        return queue.push(c);
    }
    bool configure(Command c) noexcept {return core.configure(c);}
    auto peaks(unsigned track) const noexcept {
        const auto packed=track<core.trackCount() ? meters[track].load(std::memory_order_relaxed) : 0;
        return std::pair<float,float>{float(packed>>32)/1000000.f,
                                      float(packed&0xffffffffu)/1000000.f};
    }
    float compressorGain(unsigned track) const noexcept {
        return track<core.trackCount() ? compressorGains[track].load(std::memory_order_relaxed) : 1.f;
    }
    int sampleRate() const noexcept { return core.sampleRate(); }
    bool stopPending() const noexcept {return stopping.load();}
    // Stop is block-boundary priority, not a promise of immediate hardware silence.
    void process(const float* const* in,std::size_t channels,float* l,float* r,std::size_t n,int rate,bool connected=true,bool clampOutput=true) noexcept {
        const bool stop=stopping.load();
        if(stop||core.failed()){
            discard(stop&&!core.failed());
            if(stop&&!core.failed())core.commands.push({Action::stop});
        }else{
            Command c{};
            for(unsigned i=0;i<32&&queue.pop(c);++i)core.commands.push(c);
        }
        core.process(in,channels,l,r,n,rate,connected,clampOutput);
        publish();
        if(stop)stopping.store(false);
    }
    // Called by the processing owner only after the device has stopped invoking callbacks.
    // Does not require a future callback to mark an unfinished take interrupted.
    void disconnectAfterQuiescence() noexcept {
        float l=0,r=0;
        process(nullptr,0,&l,&r,1,0,false);
    }
    bool read(Status& out) const noexcept {
        for(int i=0;i<16;++i){
            const auto before=generation.load();
            if(before&1u)continue;
            Status next{position.load(),captured.load(),rejected.load(),discardedPublished.load(),
                        static_cast<Take>(take.load()),playing.load(),failed.load()};
            if(before==generation.load()){out=next;return true;}
        }
        return false;
    }
    std::size_t copyPublished(float* out, std::size_t offset, std::size_t limit) const noexcept {
        const auto end = captured.load();
        if (offset >= end || !limit) return 0;
        const auto count = std::min(end - offset, limit);
        core.copyCaptured(out, offset, count);
        return count;
    }
    std::vector<float> takeAfterStop() const {return core.takeAfterStop();}
};
} // namespace mp::io
