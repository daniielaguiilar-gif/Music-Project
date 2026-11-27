#pragma once
#include "../native-session/engine.hpp"
#include <array>
#include <atomic>

namespace mp::io {
enum class Action { play, pause, stop, seek, record, finish, effect, mix };
struct Command { Action action; Frame value=0; unsigned slot=0; int kind=0; float first=0, second=0; };
// Exactly one producer and one consumer. Full queue rejects new commands.
class Commands {
    static constexpr unsigned size=32;
    std::array<Command,size> slots{};
    std::atomic<unsigned> read{0}, write{0};
    static_assert(std::atomic<unsigned>::is_always_lock_free);
public:
    bool push(Command c) noexcept {
        auto w=write.load(std::memory_order_relaxed), r=read.load(std::memory_order_acquire);
        if(w-r==size)return false;
        slots[w%size]=c;write.store(w+1,std::memory_order_release);return true;
    }
    bool pop(Command& c) noexcept {
        auto r=read.load(std::memory_order_relaxed),w=write.load(std::memory_order_acquire);
        if(r==w)return false;
        c=slots[r%size];read.store(r+1,std::memory_order_release);return true;
    }
};
enum class Take { idle, recording, finished, interrupted, full };
// Prepare before processing. Single callback owner; inspect only after quiescence.
// Adapter supplies valid, disjoint output buffers, valid input array and exact rate.
class Core {
    Engine engine;
    const int inputChannel, rate;
    const std::size_t maxBlock;
    std::vector<float> captured;
    std::size_t used=0;
    Take take=Take::idle;
    bool fault=false;
    unsigned rejected=0;
    const std::string play="transport.play", pause="transport.pause", stop="transport.stop", seek="transport.seek";
    static std::size_t capacity(int r,int channel,std::size_t frames,std::size_t block){
        if(channel<0||channel>63||!frames||frames>std::size_t(r)*30||!block||block>4096)
            throw std::invalid_argument("invalid preparation");
        return frames;
    }
    void apply(Command c) noexcept {
        bool ok=true;
        switch(c.action){
            case Action::play:ok=engine.command(play);break;
            case Action::pause:ok=engine.command(pause);break;
            case Action::stop:ok=engine.command(stop);if(take==Take::recording)take=Take::finished;break;
            case Action::seek:ok=take!=Take::recording&&engine.command(seek,c.value);break;
            case Action::record:if(take==Take::idle)take=Take::recording;else ok=false;break;
            case Action::finish:if(take==Take::recording)take=Take::finished;else ok=false;break;
            case Action::effect:ok=engine.setEffect(std::size_t(c.value),c.slot,c.kind,c.first,c.second!=0);break;
            case Action::mix:ok=engine.setMix(std::size_t(c.value),c.first,c.second);break;
            default:ok=false;
        }
        if(!ok)++rejected;
    }
    void fail() noexcept {
        fault=true;engine.command(pause);
        if(take==Take::recording)take=Take::interrupted;
    }
public:
    Commands commands;
    Core(Session s,int channel,std::size_t frames,std::size_t block):engine(std::move(s)),inputChannel(channel),rate(engine.snapshot().rate),maxBlock(block),captured(capacity(rate,channel,frames,block)){}
    // No device or file access. Recording is never fed to output.
    void process(const float* const* inputs,std::size_t channels,float* l,float* r,std::size_t n,int actualRate,bool connected=true,bool clampOutput=true) noexcept {
        if(!l||!r||l==r){fail();return;}
        auto silence=[&]{std::fill_n(l,n,0.f);std::fill_n(r,n,0.f);};
        if(fault){silence();return;}
        if(!connected||actualRate!=rate||n>maxBlock){fail();silence();return;}
        Command c{};for(unsigned i=0;i<32&&commands.pop(c);++i)apply(c);
        if(take==Take::recording){
            if(!inputs||std::size_t(inputChannel)>=channels||!inputs[inputChannel]){fail();silence();return;}
            auto count=std::min(n,captured.size()-used);
            for(std::size_t i=0;i<count;++i){float v=inputs[inputChannel][i];if(!std::isfinite(v)||std::abs(v)>1.f){fail();silence();return;}}
            std::copy_n(inputs[inputChannel],count,captured.data()+used);used+=count;
            if(used==captured.size())take=Take::full;
        }
        engine.pull(l,r,n);
        if(clampOutput) for(std::size_t i=0;i<n;++i){l[i]=std::clamp(l[i],-1.f,1.f);r[i]=std::clamp(r[i],-1.f,1.f);}
    }
    bool configure(Command c) noexcept {
        if (c.action==Action::effect)
            return engine.setEffect(std::size_t(c.value),c.slot,c.kind,c.first,c.second!=0);
        if (c.action==Action::mix)
            return engine.setMix(std::size_t(c.value),c.first,c.second);
        return false;
    }
    auto peaks(std::size_t track) const noexcept {return engine.peaks(track);}
    float compressorGain(std::size_t track) const noexcept {return engine.compressorGain(track);}
    auto trackCount() const noexcept {return engine.trackCount();}
    int sampleRate() const noexcept { return rate; }
    Take state() const noexcept {return take;}
    bool failed() const noexcept {return fault;}
    bool playing() const noexcept {return engine.isPlaying();}
    std::size_t capturedFrames() const noexcept {return used;}
    Frame position() const noexcept {return engine.position();}
    unsigned rejectedCommands() const noexcept {return rejected;}
    // The caller has acquired the published frame count. Written samples are immutable.
    void copyCaptured(float* out, std::size_t offset, std::size_t count) const noexcept {
        std::copy_n(captured.data() + offset, count, out);
    }
    std::vector<float> takeAfterStop() const {
        if(take==Take::recording||take==Take::idle)throw std::logic_error("take not finalized");
        return {captured.begin(),captured.begin()+used};
    }
};
} // namespace mp::io
