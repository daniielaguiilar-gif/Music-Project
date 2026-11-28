#include "engine.hpp"
#include <cassert>
#include <iostream>
using namespace mp;
int main() {
    Session s{48000,"session-A",{{"rev-A",{.125f,.25f,.5f,.75f}}},{{0,1,3,1,1,.5f},{0,0,2,2,.5f,1}}};
    Engine e(s); float l[8],r[8];
    assert(e.duration()==4 && e.command("transport.play") && e.pull(l,r,2));
    assert(l[0]==0&&l[1]==.25f&&r[1]==.125f&&e.position()==2);
    assert(e.pull(l,r,6));
    assert(l[0]==.5625f&&r[0]==.375f&&l[1]==.875f&&r[1]==.625f);
    assert(l[2]==0&&r[5]==0&&!e.isPlaying()&&e.position()==4);
    std::cout<<"PASS block mixing, source offset, stereo gains and end padding\n";
    assert(e.command("transport.play")&&e.pull(l,r,1)&&e.position()==1);
    assert(e.command("transport.pause")&&e.pull(l,r,4)&&l[0]==0&&e.position()==1);
    assert(e.command("transport.seek",3)&&e.command("transport.play")&&e.pull(l,r,1)&&l[0]==.875f);
    assert(e.command("transport.stop")&&e.position()==0&&!e.isPlaying());
    std::cout<<"PASS pause/resume, seek and stop\n";
    assert(e.setLoop(1,3)&&e.command("transport.play")&&e.pull(l,r,7));
    for(int i=0;i<7;++i)assert(l[i]==(i%2?.5625f:.25f));
    assert(e.position()==2&&e.isPlaying());
    std::cout<<"PASS multiple loop wraps within one block\n";
    assert(!e.setLoop(3,1)&&!e.command("transport.seek",4)&&!e.command("unknown")&&e.position()==2);
    e.clearLoop(); assert(e.pull(l,r,2)&&l[0]==.5625f&&l[1]==.875f&&!e.isPlaying());
    std::cout<<"PASS invalid commands and loop removal\n";
    s.media[0].mono[1]=0; s.clips[0].left=0;
    assert(e.command("transport.play")&&e.pull(l,r,2)&&l[1]==.25f);
    std::cout<<"PASS prepared session independent of later source edits\n";
    auto a=openSampler(e,0), b=openSampler(e,0); a.gain=.5f;
    assert(a.revision=="rev-A"&&a.context=="session-A");
    assert(a.render(60)==std::vector<float>({.125f,.25f,.375f}));
    assert(b.render(72)==std::vector<float>({.25f,.75f}));
    assert(b.render(48).size()==6&&e.snapshot().media[0].mono[1]==.25f);
    std::cout<<"PASS pinned raw region, independent sampler gain and pitch render\n";
    try { auto bad=s;bad.clips[0].length=999;Engine x(bad);assert(false); } catch(const std::invalid_argument&){}
    try { auto bad=s;bad.media[0].mono[0]=std::numeric_limits<float>::quiet_NaN();Engine x(bad);assert(false); } catch(const std::invalid_argument&){}
    try { b.render(128);assert(false); } catch(const std::invalid_argument&){}
    std::cout<<"PASS invalid source/range/note validation\n";
    Engine empty({48000,"empty-session",{}, {}});assert(empty.command("transport.play")&&!empty.isPlaying()&&empty.pull(l,r,8)&&l[7]==0);
    std::cout<<"PASS empty session remains silent\n";
    Engine one(e.snapshot()), split(e.snapshot());one.command("transport.play");split.command("transport.play");
    float ll[8],rr[8];assert(one.pull(l,r,8)&&split.pull(ll,rr,3)&&split.pull(ll+3,rr+3,5));
    for(int i=0;i<8;++i)assert(l[i]==ll[i]&&r[i]==rr[i]);
    std::cout<<"PASS output invariant to block partition\n";
    Session distant{48000,"distant",{{"rev",{.125f,.25f,.5f,.75f}}},{{0,2,2,std::numeric_limits<Frame>::max()-2,1,1}}};
    Engine far(distant); assert(far.command("transport.seek",std::numeric_limits<Frame>::max()-2)&&far.command("transport.play")&&far.pull(l,r,3));
    assert(l[0]==.5f&&l[1]==.75f&&l[2]==0&&!far.isPlaying());
    std::cout<<"PASS large timeline offset without signed overflow\n";
}
