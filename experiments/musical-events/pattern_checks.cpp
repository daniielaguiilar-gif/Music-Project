#include "pattern.hpp"
#include <cassert>
#include <iostream>
using namespace mp;
using namespace mp::events;
int main(){
    auto p=fromGrid("beat",16,240,{{0,60,127,0,120},{4,60,64,10,120},{8,64,96,-10,120}});
    assert(p.notes.size()==3&&p.notes[1].start==970&&p.notes[2].start==1910&&p.notes[1].velocity==64);
    assert(schedule(p,120,48000)[2].frame==24250);
    std::cout<<"PASS grid uses common note scheduler and preserves timing offsets\n";
    auto edit=p;edit.notes[1].pitch=67;assert(p.notes[1].pitch==60&&edit.notes[1].pitch==67);
    std::cout<<"PASS independent piano-roll-style event edit\n";
    for(auto invalid:std::vector<Step>{{-1,60,127,0,1},{0,60,127,-1,1},{15,60,127,0,241},{0,128,127,0,1}}){bool rejected=false;try{fromGrid("beat",16,240,{invalid});}catch(const std::invalid_argument&){rejected=true;}assert(rejected);}
    std::cout<<"PASS invalid/out-of-bounds grid entries rejected\n";
    Engine e({48000,"origin",{{"rev",std::vector<float>(100,.25f)}},{{0,0,100,0,1,1}}});auto a=openSampler(e,0),b=a;b.source.assign(100,.125f);b.revision="rev-B";
    Player first(a,p,120,48000),second(b,p,120,48000);float x[16],y[16];first.render(x,16);second.render(y,16);assert(x[0]==.25f&&y[0]==.125f&&p.notes[0].pitch==60);
    std::cout<<"PASS same pattern drives alternate sample sources\n";
    Recorder rec("new-session");Typing t;Tick time=1;auto emit=[&](NoteEvent n){assert(rec.input(1,n,time));};t.setActive(true,emit);assert(t.down('A',false,false,false,emit));time=3;assert(t.up('A',emit));auto raw=rec.finish(4);auto assisted=quantize(raw,2,100);Player recorded(a,assisted,120,48000);float output[128];recorded.render(output,128);assert(output[49]==0&&output[50]>0&&output[99]>0&&output[100]==0&&raw.notes[0].start==1&&assisted.raw[0].tick==1);
    std::cout<<"PASS end-to-end typing capture, quantize, schedule and sampler render\n";
}
