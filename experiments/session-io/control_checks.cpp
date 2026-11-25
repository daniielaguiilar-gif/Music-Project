#include "control.hpp"
#include <cassert>
#include <iostream>
#include <thread>
using namespace mp;
using namespace mp::io;
static Session session(){return {48000,"test",{{"fixture",std::vector<float>(48000,.25f)}},{{0,0,48000,0,1,1}}};}
static Status status(const Controlled& c){Status s;assert(c.read(s));return s;}
int main(){
    float l[4]{},r[4]{},x[4]{.1f,.2f,.3f,.4f};const float* in[]{x};
    Controlled c(session(),0,16,4);
    assert(c.submit({Action::play}));assert(c.submit({Action::record}));c.process(in,1,l,r,4,48000);
    auto before=status(c);assert(before.position==4&&before.captured==4&&before.playing&&before.take==Take::recording);
    for(int i=0;i<32;++i){assert(c.submit({Action::play}));}assert(!c.submit({Action::play}));
    assert(c.submit({Action::stop}));assert(c.stopPending());assert(!c.submit({Action::play}));
    c.process(in,1,l,r,4,48000);auto after=status(c);
    assert(!c.stopPending()&&!after.playing&&after.position==0&&after.take==Take::finished&&after.captured==4&&after.discarded==32);
    assert(l[0]==0&&r[3]==0&&c.takeAfterStop()==std::vector<float>(x,x+4));
    std::cout<<"PASS priority stop at saturated queue and exact finalized prefix\n";
    assert(c.submit({Action::play}));c.process(nullptr,0,l,r,4,48000);assert(status(c).playing&&l[0]==.25f);
    std::cout<<"PASS explicit resume after acknowledgement\n";
    Controlled d(session(),0,16,4);assert(d.submit({Action::record}));d.process(in,1,l,r,4,48000);d.disconnectAfterQuiescence();auto bad=status(d);
    assert(bad.failed&&!bad.playing&&bad.take==Take::interrupted&&bad.captured==4&&!d.submit({Action::play}));
    assert(d.takeAfterStop()==std::vector<float>(x,x+4));
    std::cout<<"PASS disconnect without another device callback\n";
    Controlled f(session(),0,16,4);assert(f.submit({Action::record}));f.process(in,1,l,r,4,48000);assert(f.submit({Action::stop}));f.disconnectAfterQuiescence();
    assert(status(f).take==Take::interrupted&&!f.stopPending());
    std::cout<<"PASS fault wins over pending normal stop\n";
    Controlled g(session(),0,48000,4);assert(g.submit({Action::play}));assert(g.submit({Action::record}));
    std::atomic<bool> done{false};std::thread worker([&]{float a[4],b[4];for(int i=0;i<12000;++i)g.process(in,1,a,b,4,48000);done.store(true);});
    unsigned reads=0;do{Status s;if(g.read(s)){assert(s.position==Frame(s.captured));assert(s.position>=0&&s.position<=48000);if(s.take==Take::full)assert(s.captured==48000&&!s.playing);++reads;}}while(!done.load());worker.join();
    assert(reads>0&&status(g).captured==48000&&status(g).take==Take::full);
    std::cout<<"PASS concurrent coherent status publication\n";
}
