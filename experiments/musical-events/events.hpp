#pragma once
#include "../musical-typing/typing.hpp"
#include "../native-session/engine.hpp"
#include <map>
#include <tuple>

namespace mp::events {
// Bounded offline contract: 960 ticks/quarter, integer BPM, maximum 1e9 ticks.
using Tick = std::int64_t;
constexpr Tick ppq=960, maxTick=1000000000;
struct Note { int id, pitch, velocity; Tick start, duration; };
struct Raw { int source; NoteEvent event; Tick tick; };
struct Phrase { std::string context; std::vector<Note> notes; std::vector<Raw> raw; bool closedHeld=false; };
inline bool valid(const Note& n) {
    return n.id>=0 && n.pitch>=0 && n.pitch<=127 && n.velocity>=1 && n.velocity<=127 &&
        n.start>=0 && n.start<maxTick && n.duration>0 && n.duration<=maxTick-n.start;
}
class Recorder {
    Phrase phrase;
    std::map<std::pair<int,int>,std::size_t> held;
    Tick last=0;
    bool finished=false;
public:
    explicit Recorder(std::string context):phrase{std::move(context),{},{},false} {
        if(phrase.context.empty())throw std::invalid_argument("context required");
    }
    bool input(int source, NoteEvent e, Tick t) {
        if(finished||source<0||e.voice<0||e.note<0||e.note>127||t<last||t<0||t>=maxTick)return false;
        auto key=std::make_pair(source,e.voice); auto it=held.find(key);
        if(e.kind==NoteEvent::Kind::on) {
            if(it!=held.end()||e.velocity<1||e.velocity>127||phrase.notes.size()>=100000)return false;
            auto id=phrase.notes.size(); phrase.notes.push_back({int(id),e.note,e.velocity,t,0}); held[key]=id;
        } else if(e.kind==NoteEvent::Kind::off) {
            if(it==held.end())return false;
            auto& n=phrase.notes[it->second]; if(n.pitch!=e.note||t<=n.start)return false;
            n.duration=t-n.start; held.erase(it);
        } else return false;
        phrase.raw.push_back({source,e,t});last=t;return true;
    }
    Phrase finish(Tick t) {
        if(finished||t<last||t>maxTick||(!held.empty()&&t<=last))throw std::invalid_argument("invalid finish");
        phrase.closedHeld=!held.empty();
        for(auto item:held){auto& n=phrase.notes[item.second];n.duration=t-n.start;}
        held.clear();finished=true;return phrase;
    }
};
// Transform a copy; raw timing and source remain attached. Start-only, integer strength percent.
inline Phrase quantize(Phrase p, Tick grid, int strength) {
    if(grid<1||grid>maxTick||strength<0||strength>100)throw std::invalid_argument("invalid quantize");
    for(auto& n:p.notes){if(!valid(n))throw std::invalid_argument("invalid note");
        Tick target=((n.start+grid/2)/grid)*grid;
        n.start=std::clamp(n.start+(target-n.start)*strength/100,Tick(0),maxTick-n.duration);
    }return p;
}
struct Timed { Frame frame; bool on; int id,pitch,velocity; };
inline Frame frameAt(Tick t,int bpm,int rate) {
    if(t<0||t>maxTick||bpm<20||bpm>400||rate<8000||rate>192000)throw std::invalid_argument("invalid clock");
    const Frame d=Frame(bpm)*ppq;return (t*60*rate+d/2)/d;
}
inline std::vector<Timed> schedule(const Phrase& p,int bpm,int rate) {
    frameAt(0,bpm,rate);std::vector<Timed> out;std::map<int,bool> ids;
    for(auto n:p.notes){if(!valid(n)||!ids.emplace(n.id,true).second)throw std::invalid_argument("invalid note/duplicate id");
        Frame a=frameAt(n.start,bpm,rate),b=std::max(a+1,frameAt(n.start+n.duration,bpm,rate));
        out.push_back({a,true,n.id,n.pitch,n.velocity});out.push_back({b,false,n.id,n.pitch,0});}
    std::sort(out.begin(),out.end(),[](auto a,auto b){return std::tie(a.frame,a.on,a.id)<std::tie(b.frame,b.on,b.id);});return out;
}
// Sample voice engine: one-shot source, note-off ends voice immediately. No allocation in render.
class Player {
    struct Voice {bool active=false;int id=-1;double pos=0,step=1;float gain=0;};
    std::array<Voice,32> voices{};
    const Sampler sample;
    const std::vector<Timed> timeline;
    std::size_t next=0;Frame cursor=0;
    bool overflow=false;
    void event(Timed e) noexcept {
        if(!e.on){for(auto& v:voices)if(v.active&&v.id==e.id)v.active=false;return;}
        auto it=std::find_if(voices.begin(),voices.end(),[](auto v){return !v.active;});
        if(it==voices.end()){overflow=true;return;}
        *it={true,e.id,0,std::exp2((e.pitch-sample.root)/12.0),sample.gain*float(e.velocity)/127.f};
    }
public:
    Player(Sampler s,const Phrase& p,int bpm,int rate):sample(std::move(s)),timeline(schedule(p,bpm,rate)){
        if(sample.source.empty()||sample.revision.empty()||sample.context.empty()||sample.root<0||sample.root>127||!std::isfinite(sample.gain)||std::abs(sample.gain)>4)throw std::invalid_argument("invalid sampler");
        for(float v:sample.source)if(!std::isfinite(v)||std::abs(v)>1)throw std::invalid_argument("invalid sample");
    }
    bool droppedVoice()const noexcept{return overflow;}
    void render(float* out,std::size_t n)noexcept{
        for(std::size_t i=0;i<n;++i){
            if(cursor==std::numeric_limits<Frame>::max()){out[i]=0;continue;}
            while(next<timeline.size()&&timeline[next].frame==cursor)event(timeline[next++]);
            float sum=0;for(auto& v:voices)if(v.active){auto j=std::size_t(v.pos);auto k=std::min(j+1,sample.source.size()-1);double f=v.pos-j;sum+=float((sample.source[j]*(1-f)+sample.source[k]*f)*v.gain);v.pos+=v.step;if(v.pos>=double(sample.source.size()))v.active=false;}
            out[i]=sum;++cursor;
        }
    }
};
} // namespace mp::events
