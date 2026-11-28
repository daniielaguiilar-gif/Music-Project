#include "events.hpp"
#include <cassert>
#include <iostream>
using namespace mp;
using namespace mp::events;
int main(){
    Recorder r("session-A");Typing t;Tick tick=13;
    auto emit=[&](NoteEvent e){assert(r.input(1,e,tick));};t.setActive(true,emit);
    assert(t.down('A',false,false,false,emit));tick=31;assert(t.down('D',false,false,false,emit));tick=254;assert(t.up('A',emit));tick=300;assert(t.up('D',emit));
    auto p=r.finish(400);assert(p.notes.size()==2&&p.raw.size()==4&&p.notes[0].start==13&&p.notes[0].duration==241&&p.context=="session-A"&&!p.closedHeld);
    std::cout<<"PASS typing capture preserves raw note timing and context\n";
    auto q=quantize(p,240,100);assert(q.notes[0].start==0&&q.notes[0].duration==241&&p.notes[0].start==13&&q.raw[0].tick==13);
    assert(quantize(p,240,0).notes[0].start==13&&quantize(p,240,50).notes[0].start==7);
    std::cout<<"PASS independent reversible quantization\n";
    Recorder s("session-B");assert(s.input(1,{NoteEvent::Kind::on,0,60,100},10));assert(s.input(2,{NoteEvent::Kind::on,0,60,90},11));
    assert(!s.input(1,{NoteEvent::Kind::off,0,61,0},12)&&!s.input(1,{NoteEvent::Kind::off,0,60,0},9));
    assert(s.input(1,{NoteEvent::Kind::off,0,60,0},20));auto held=s.finish(30);assert(held.closedHeld&&held.notes[1].duration==19&&held.raw.size()==3&&!s.input(1,{NoteEvent::Kind::on,1,62,90},31));
    std::cout<<"PASS source identity, invalid events and explicit held-note closure\n";
    assert(frameAt(960,120,48000)==24000&&frameAt(480,60,48000)==24000);
    Phrase pattern{"pattern",{{0,60,127,0,1},{1,60,127,1,1}}, {},false};auto ev=schedule(pattern,120,48000);
    assert(ev.size()==4&&ev[1].frame==25&&!ev[1].on&&ev[2].on&&ev[2].frame==25);
    std::cout<<"PASS tempo conversion and same-frame release precedence\n";
    try{auto bad=pattern;bad.notes[1].id=0;schedule(bad,120,48000);assert(false);}catch(const std::invalid_argument&){}
    try{quantize(p,0,100);assert(false);}catch(const std::invalid_argument&){}
    try{schedule(pattern,0,48000);assert(false);}catch(const std::invalid_argument&){}
    std::cout<<"PASS invalid pattern and clock rejection\n";
    Engine engine({48000,"origin",{{"rev-A",std::vector<float>(100,.25f)}},{{0,0,100,0,.5f,.5f}}});auto a=openSampler(engine,0);auto b=a;b.gain=.5f;
    Phrase chord{"chord",{{0,60,127,0,2},{1,72,127,0,2}}, {},false};Player player(a,chord,120,48000),alt(b,chord,120,48000);float x[128],y[128];player.render(x,128);alt.render(y,128);
    assert(x[0]==.5f&&x[49]==.5f&&x[50]==0&&y[0]==.25f&&a.revision=="rev-A"&&engine.snapshot().media[0].mono[0]==.25f);
    std::cout<<"PASS overlapping sampled notes, independent gain and preserved source\n";
    Player whole(a,chord,120,48000),blocks(a,chord,120,48000);whole.render(x,128);blocks.render(y,17);blocks.render(y+17,111);for(int i=0;i<128;++i)assert(x[i]==y[i]);
    std::cout<<"PASS scheduled playback invariant to block boundaries\n";
    Phrase crowded{"crowded",{}, {},false};for(int i=0;i<33;++i)crowded.notes.push_back({i,60,127,0,2});Player many(a,crowded,120,48000);many.render(x,1);assert(many.droppedVoice());
    std::cout<<"PASS bounded voice capacity explicitly reports overflow\n";
}
