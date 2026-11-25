#pragma once
#include <algorithm>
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
struct Clip { std::size_t media; Frame source, length, position; float left, right; };
struct Session { int rate; std::string context; std::vector<Media> media; std::vector<Clip> clips; };

class Engine {
public:
    explicit Engine(Session session) : state(std::move(session)) {
        if (state.rate < 8000 || state.rate > 192000 || state.context.empty())
            throw std::invalid_argument("invalid session");
        for (const auto& m : state.media) {
            if (m.revision.empty() || m.mono.size() > std::size_t(std::numeric_limits<Frame>::max()))
                throw std::invalid_argument("invalid media");
            for (float v : m.mono) if (!std::isfinite(v) || std::abs(v) > 1.0f)
                throw std::invalid_argument("invalid media sample");
        }
        for (const auto& c : state.clips) {
            if (c.media >= state.media.size() || c.source < 0 || c.length <= 0 || c.position < 0 ||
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
        else if (action=="transport.stop") { playing=false; cursor=looping?lo:0; }
        else if (action=="transport.seek") {
            if (value<0 || value>end || (looping && (value<lo || value>=hi))) return false;
            cursor=value;
            if (cursor==end) playing=false;
        } else return false;
        return true;
    }
    // Caller provides two valid distinct n-frame buffers. Float mix intentionally not clipped.
    bool pull(float* left, float* right, std::size_t n) noexcept {
        if (!left || !right || left==right) return false;
        std::fill_n(left,n,0.f); std::fill_n(right,n,0.f);
        std::size_t written=0;
        while (playing && written<n) {
            const Frame boundary=looping?hi:end;
            const Frame available=boundary-cursor;
            if (available<=0) { if(looping)cursor=lo; else playing=false; continue; }
            const auto count=std::min<std::size_t>(n-written,std::size_t(available));
            const Frame last=cursor+Frame(count);
            for (const auto& c:state.clips) {
                const Frame a=std::max(cursor,c.position), b=std::min(last,c.position+c.length);
                if (a>=b) continue;
                const auto& samples=state.media[c.media].mono;
                for(Frame f=a;f<b;++f) {
                    float v=samples[std::size_t(c.source+(f-c.position))];
                    auto ix=written+std::size_t(f-cursor);
                    left[ix]+=v*c.left; right[ix]+=v*c.right;
                }
            }
            cursor=last; written+=count;
            if(cursor==boundary) { if(looping)cursor=lo; else playing=false; }
        }
        return true;
    }
    const Session& snapshot() const noexcept { return state; }
private:
    const Session state;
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
