#include "typing.hpp"
#include <cassert>
#include <iostream>
#include <vector>
using namespace mp;
int main(){
    Typing t; SineInstrument synth(48000); std::vector<NoteEvent> events;
    auto emit=[&](NoteEvent e){events.push_back(e);assert(synth.event(e));};
    auto press=[&](char c){return t.down(c,false,false,false,emit);};
    assert(!press('A'));t.setActive(true,emit);assert(press('a')&&press('W')&&press('D')&&press('G'));
    assert(events.size()==4&&events[0].note==60&&events[1].note==61&&events[2].note==64&&events[3].note==67&&synth.activeVoices()==4);
    std::cout<<"PASS chromatic mapping and simultaneous voices\n";
    assert(t.down('A',false,true,false,emit)&&press('A')&&events.size()==4);
    std::cout<<"PASS repeat suppression\n";
    assert(press('X')&&t.root()==72&&t.up('a',emit)&&events.back().note==60&&events.back().kind==NoteEvent::Kind::off);
    assert(press('A')&&events.back().note==72);
    std::cout<<"PASS octave changes preserve held-note identity\n";
    assert(!t.down('S',true,false,false,emit)&&!t.down('S',false,false,true,emit)&&!press('R'));
    std::cout<<"PASS reserved shortcut and text-entry routing\n";
    t.releaseAll(emit);assert(synth.activeVoices()==0&&!t.up('D',emit));
    std::cout<<"PASS focus-loss release and stale key-up\n";
    for(int i=0;i<20;++i)press('Z');
    assert(t.root()==0);
    for(int i=0;i<20;++i)press('X');
    assert(t.root()==108);
    for(int i=0;i<30;++i)press('C');
    assert(t.strength()==1);
    for(int i=0;i<30;++i)press('V');
    assert(t.strength()==127);assert(press('K')&&events.back().note==120&&events.back().velocity==127);t.setActive(false,emit);
    assert(synth.activeVoices()==0&&!press('A'));
    std::cout<<"PASS bounded controls and mode exit\n";
    SineInstrument s(48000), q(48000);NoteEvent a{NoteEvent::Kind::on,0,69,100},b{NoteEvent::Kind::on,1,72,100};
    assert(s.event(a)&&s.event(b)&&q.event(a)&&q.event(b));float x[512],y[512];s.render(x,512);q.render(y,137);q.render(y+137,375);
    bool nonzero=false;for(int i=0;i<512;++i){assert(x[i]==y[i]&&std::abs(x[i])<=0.1f);nonzero|=x[i]!=0;}assert(nonzero);
    std::cout<<"PASS audible signal samples, bounded mix and block partition\n";
    assert(s.event({NoteEvent::Kind::off,0,60,0})&&s.activeVoices()==2);assert(s.event({NoteEvent::Kind::off,0,69,0})&&s.activeVoices()==1);s.panic();s.render(x,512);for(float v:x)assert(v==0);
    assert(!s.event({NoteEvent::Kind::on,13,60,100}));
    std::cout<<"PASS voice identity, invalid event and panic\n";
}
