#pragma once
#include "events.hpp"

namespace mp::events {
// A grid is an editing representation of note events, not a second playback engine.
struct Step { int index,pitch,velocity; Tick offset,duration; };
inline Phrase fromGrid(std::string context,int count,Tick stepTicks,const std::vector<Step>& steps) {
    if(context.empty()||count<1||count>1024||stepTicks<1||stepTicks>maxTick/count||steps.size()>100000)
        throw std::invalid_argument("invalid grid");
    const Tick length=count*stepTicks;
    Phrase p{std::move(context),{},{},false};
    for(const auto& s:steps){
        if(s.index<0||s.index>=count||s.offset<=-stepTicks||s.offset>=stepTicks)
            throw std::invalid_argument("invalid step");
        Note n{int(p.notes.size()),s.pitch,s.velocity,s.index*stepTicks+s.offset,s.duration};
        if(!valid(n)||n.start+n.duration>length)throw std::invalid_argument("step outside pattern");
        p.notes.push_back(n);
    }
    return p;
}
} // namespace mp::events
