#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string_view>

namespace mp {
struct NoteEvent { enum class Kind { on, off }; Kind kind; int voice, note, velocity; };
// UI-side adapter: emit is synchronous and must accept every event. No hardware I/O.
class Typing {
    static constexpr std::string_view keys = "AWSEDFTGYHUJK";
    std::array<int,13> held{};
    int base=60, velocity=96;
    bool active=false;
    static char upper(char k) { return k>='a'&&k<='z'?char(k-'a'+'A'):k; }
public:
    Typing(){held.fill(-1);}
    int root() const noexcept {return base;}
    int strength() const noexcept {return velocity;}
    template<class Emit> void releaseAll(Emit emit) {
        for(std::size_t i=0;i<held.size();++i) if(held[i]>=0){emit(NoteEvent{NoteEvent::Kind::off,int(i),held[i],0});held[i]=-1;}
    }
    template<class Emit> void setActive(bool enabled, Emit emit){if(!enabled)releaseAll(emit);active=enabled;}
    // Return true when the typing adapter consumes an input. Modifiers reserved for shortcuts.
    template<class Emit> bool down(char raw,bool modifier,bool repeat,bool textEntry,Emit emit){
        if(!active||modifier||textEntry)return false;
        char k=upper(raw); auto i=keys.find(k);
        if(i!=keys.npos){if(!repeat&&held[i]<0){held[i]=base+int(i);emit(NoteEvent{NoteEvent::Kind::on,int(i),held[i],velocity});}return true;}
        if(k=='Z'||k=='X'||k=='C'||k=='V'){
            if(!repeat){if(k=='Z')base=std::max(0,base-12);if(k=='X')base=std::min(108,base+12);if(k=='C')velocity=std::max(1,velocity-8);if(k=='V')velocity=std::min(127,velocity+8);}return true;
        }
        return false;
    }
    // Releases use the original note, even after an octave shift or focus change.
    template<class Emit> bool up(char raw,Emit emit){auto i=keys.find(upper(raw));if(i==keys.npos||held[i]<0)return false;emit(NoteEvent{NoteEvent::Kind::off,int(i),held[i],0});held[i]=-1;return true;}
};

// Native sine instrument experiment. Events and render are serialized on one owner thread.
// Distinct voice slots retain identity even when two keys map to the same pitch.
class SineInstrument {
    struct Voice {bool active=false;int note=-1;double phase=0,increment=0;float amplitude=0;};
    std::array<Voice,13> voices{};
    double rate;
public:
    explicit SineInstrument(double sampleRate):rate(sampleRate>0&&std::isfinite(sampleRate)?sampleRate:48000){}
    bool event(NoteEvent e) noexcept {
        if(e.voice<0||e.voice>=int(voices.size())||e.note<0||e.note>127)return false;
        auto& v=voices[std::size_t(e.voice)];
        if(e.kind==NoteEvent::Kind::off){if(v.active&&v.note==e.note)v.active=false;return true;}
        if(e.velocity<1||e.velocity>127)return false;
        double f=440*std::exp2((e.note-69)/12.0);
        if(f>=rate/2)return false;
        v={true,e.note,0,6.283185307179586*f/rate,float(e.velocity/127.0*0.1/voices.size())};return true;
    }
    void panic() noexcept {for(auto& v:voices)v.active=false;}
    std::size_t activeVoices() const noexcept {return std::count_if(voices.begin(),voices.end(),[](const auto& v){return v.active;});}
    void render(float* output,std::size_t n) noexcept {
        for(std::size_t i=0;i<n;++i){float sum=0;for(auto& v:voices)if(v.active){sum+=v.amplitude*float(std::sin(v.phase));v.phase+=v.increment;if(v.phase>=6.283185307179586)v.phase-=6.283185307179586;}output[i]=sum;}
    }
};
} // namespace mp
