#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
#include <utility>

// Exploratory block renderer: prepare and command on the owning thread only.
// Commands run between blocks. No concurrent UI/audio access or device backend.
namespace mp {
using Frame = std::int64_t;
struct Media { std::string revision; std::vector<float> mono; };
struct Clip { std::size_t media; Frame source, length, position; float left, right; std::size_t track=0; };
struct Session { int rate; std::string context; std::vector<Media> media; std::vector<Clip> clips; std::size_t tracks=0; Frame arrangementEnd=0; };

struct Effect {
    int kind=0;
    float value=1;
    bool bypass=false;
    double memory[2]{};
    float process(float input, unsigned ch, double smooth, float& compressorGain) noexcept {
        if (bypass || !kind) return input;
        if (kind==1) return input*value;
        auto& level=memory[ch];
        if (kind==2) {
            level+=smooth*(input-level);
            return float(level+(input-level)*value);
        }
        const double magnitude=std::abs(input);
        level+=(magnitude>level ? smooth : smooth*.025)*(magnitude-level);
        if (level<=value) return input;
        const auto gain=float(std::pow(value/level,.75));
        compressorGain*=gain;
        return input*gain;
    }
};

struct Track {
    float left=1, right=1;
    std::array<Effect,16> effects{};
    std::size_t effectCount=0;
    float inputPeak=0, outputPeak=0, compressorGain=1;
};

class Engine {
public:
    explicit Engine(Session session) : state(std::move(session)) {
        if (state.rate < 8000 || state.rate > 192000 || state.context.empty())
            throw std::invalid_argument("invalid session");
        if (state.tracks>16 || state.arrangementEnd<0)
            throw std::invalid_argument("invalid track graph");
        tracks.resize(state.tracks);
        end=state.arrangementEnd;
        shelf=1-std::pow(.91,48000.0/state.rate);
        follower=1-std::pow(.92,48000.0/state.rate);
        for (const auto& m : state.media) {
            if (m.revision.empty() || m.mono.size() > std::size_t(std::numeric_limits<Frame>::max()))
                throw std::invalid_argument("invalid media");
            for (float v : m.mono) if (!std::isfinite(v) || std::abs(v) > 1.0f)
                throw std::invalid_argument("invalid media sample");
        }
        for (const auto& c : state.clips) {
            if ((state.tracks && c.track>=state.tracks) || c.media >= state.media.size() || c.source < 0 || c.length <= 0 || c.position < 0 ||
                c.position > std::numeric_limits<Frame>::max() - c.length ||
                !std::isfinite(c.left) || !std::isfinite(c.right) || std::abs(c.left)>4 || std::abs(c.right)>4)
                throw std::invalid_argument("invalid clip");
            auto size = Frame(state.media[c.media].mono.size());
            if (c.source > size || c.length > size-c.source) throw std::invalid_argument("clip exceeds source");
            end = std::max(end, c.position+c.length);
        }
    }
    Frame position() const noexcept { return cursor; }
    Frame duration() const noexcept { return end; }
    bool isPlaying() const noexcept { return playing; }
    bool setMix(std::size_t track,float left,float right) noexcept {
        if (track>=tracks.size() || !std::isfinite(left) || !std::isfinite(right) ||
            left<0 || left>1 || right<0 || right>1) return false;
        tracks[track].left=left;
        tracks[track].right=right;
        return true;
    }
    bool setEffect(std::size_t track,std::size_t slot,int kind,float value,bool bypass) noexcept {
        if (track>=tracks.size() || slot>=16 || kind<0 || kind>3 ||
            !std::isfinite(value) || value<=0 || value>4) return false;
        auto& effect=tracks[track].effects[slot];
        if (effect.kind!=kind || effect.bypass!=bypass) effect=Effect{};
        effect.kind=kind;
        effect.value=value;
        effect.bypass=bypass;
        if (kind) tracks[track].effectCount=std::max(tracks[track].effectCount,slot+1);
        return true;
    }
    std::pair<float,float> peaks(std::size_t track) const noexcept {
        if (track>=tracks.size()) return {};
        return {tracks[track].inputPeak,tracks[track].outputPeak};
    }
    float compressorGain(std::size_t track) const noexcept {
        return track<tracks.size() ? tracks[track].compressorGain : 1.f;
    }
    std::size_t trackCount() const noexcept { return tracks.size(); }
    bool setLoop(Frame first, Frame last) noexcept {
        if (first < 0 || first >= last || last > end) return false;
        lo=first; hi=last; looping=true;
        if (cursor < lo || cursor >= hi) cursor=lo;
        return true;
    }
    void clearLoop() noexcept { looping=false; }
    bool command(const std::string& action, Frame value=0) noexcept {
        if (action=="transport.play") {
            if (looping && (cursor<lo || cursor>=hi)) cursor=lo;
            else if (cursor==end) cursor=0;
            playing=end>0;
        } else if (action=="transport.pause") playing=false;
        else if (action=="transport.stop") { playing=false; cursor=looping?lo:0; resetEffects(); }
        else if (action=="transport.seek") {
            if (value<0 || value>end || (looping && (value<lo || value>=hi))) return false;
            cursor=value;
            resetEffects();
            if (cursor==end) playing=false;
        } else return false;
        return true;
    }
    // Caller provides two valid distinct n-frame buffers. Float mix intentionally not clipped.
    bool pull(float* left, float* right, std::size_t n) noexcept {
        if (!left || !right || left==right) return false;
        std::fill_n(left,n,0.f); std::fill_n(right,n,0.f);
        for (auto& track:tracks) { track.inputPeak=0; track.outputPeak=0; track.compressorGain=1; }
        std::size_t written=0;
        while (playing && written<n) {
            const Frame boundary=looping?hi:end;
            const Frame available=boundary-cursor;
            if (available<=0) { if(looping)cursor=lo; else playing=false; continue; }
            const auto count=std::min({n-written,std::size_t(available),scratchLeft.size()});
            const Frame last=cursor+Frame(count);
            if (tracks.empty()) sumClips(left+written,right+written,last,0);
            for (std::size_t i=0;i<tracks.size();++i) {
                auto& track=tracks[i];
                std::fill_n(scratchLeft.data(),count,0.f);
                std::fill_n(scratchRight.data(),count,0.f);
                sumClips(scratchLeft.data(),scratchRight.data(),last,i);
                for (std::size_t j=0;j<count;++j) {
                    float l=scratchLeft[j], r=scratchRight[j];
                    track.inputPeak=std::max({track.inputPeak,std::abs(l),std::abs(r)});
                    float gainLeft=1, gainRight=1;
                    for (std::size_t slot=0;slot<track.effectCount;++slot) {
                        auto& effect=track.effects[slot];
                        const double coefficient=effect.kind==2 ? shelf : follower;
                        l=effect.process(l,0,coefficient,gainLeft);
                        r=effect.process(r,1,coefficient,gainRight);
                    }
                    track.compressorGain=std::min({track.compressorGain,gainLeft,gainRight});
                    track.outputPeak=std::max({track.outputPeak,std::abs(l),std::abs(r)});
                    left[written+j]+=l*track.left;
                    right[written+j]+=r*track.right;
                }
            }
            cursor=last; written+=count;
            if(cursor==boundary) { if(looping)cursor=lo; else playing=false; }
        }
        return true;
    }
    const Session& snapshot() const noexcept { return state; }
private:
    void sumClips(float* left,float* right,Frame last,std::size_t track) const noexcept {
        for (const auto& c:state.clips) {
            if (c.track!=track) continue;
            const Frame a=std::max(cursor,c.position), b=std::min(last,c.position+c.length);
            const auto& samples=state.media[c.media].mono;
            for (Frame f=a;f<b;++f) {
                const float value=samples[std::size_t(c.source+f-c.position)];
                const auto index=std::size_t(f-cursor);
                left[index]+=value*c.left;
                right[index]+=value*c.right;
            }
        }
    }
    void resetEffects() noexcept {
        for (auto& track:tracks)
            for (auto& effect:track.effects) effect.memory[0]=effect.memory[1]=0;
    }
    const Session state;
    std::vector<Track> tracks;
    std::array<float,4096> scratchLeft{}, scratchRight{};
    double shelf=0,follower=0;
    Frame cursor=0,end=0,lo=0,hi=0;
    bool playing=false,looping=false;
};

// Separate interpretation of a pinned raw audio region; no automatic clip-gain inheritance.
struct Sampler {
    std::string revision, context;
    std::vector<float> source;
    float gain=1.f;
    int root=60;
    std::vector<float> render(int note) const {
        if (note<0 || note>127 || root<0 || root>127 || !std::isfinite(gain) || std::abs(gain)>4)
            throw std::invalid_argument("invalid sampler settings");
        const double ratio=std::exp2((note-root)/12.0);
        // Bound this offline experiment to avoid huge renders at extreme pitches.
        const double count=std::ceil(source.size()/ratio);
        if(count>10000000)throw std::length_error("sample render exceeds experiment limit");
        std::vector<float> result(std::size_t(count),0.f);
        for(std::size_t i=0;i<result.size();++i) {
            double x=std::min(i*ratio,double(source.size()-1));
            auto j=std::size_t(x), k=std::min(j+1,source.size()-1);
            result[i]=float((source[j]*(1-(x-j))+source[k]*(x-j))*gain);
        }
        return result;
    }
};
inline Sampler openSampler(const Engine& engine,std::size_t clipIndex) {
    const auto& s=engine.snapshot(); const auto& c=s.clips.at(clipIndex); const auto& m=s.media.at(c.media);
    return {m.revision,s.context,{m.mono.begin()+c.source,m.mono.begin()+c.source+c.length},1.f,60};
}
} // namespace mp
