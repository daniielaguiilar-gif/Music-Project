#include "core.hpp"
#include <cassert>
#include <iostream>
#include <thread>
using namespace mp;
using namespace mp::io;
static Session source(){return {48000,"session",{{"source",{.1f,.2f,.3f,.4f,.5f,.6f}}},{{0,0,6,0,1,.5f}}};}
int main(){
    Commands q;Command command{};
    for(int i=0;i<32;++i){assert(q.push({Action::seek,i}));}assert(!q.push({Action::play}));
    for(int i=0;i<32;++i){assert(q.pop(command)&&command.value==i);}assert(!q.pop(command));
    std::thread writer([&]{for(int i=0;i<100000;++i)while(!q.push({Action::seek,i}))std::this_thread::yield();});
    for(int i=0;i<100000;++i){while(!q.pop(command))std::this_thread::yield();assert(command.value==i);}writer.join();
    std::cout<<"PASS bounded queue and concurrent FIFO\n";
    float l[4]{},r[4]{},in[4]{.7f,-.2f,.9f,.1f};const float* inputs[]{nullptr,in};
    Core core(source(),1,8,4);
    core.process(inputs,2,l,r,2,48000);assert(l[0]==0&&core.state()==Take::idle);
    assert(core.commands.push({Action::play}));core.process(inputs,2,l,r,2,48000);assert(l[0]==.1f&&r[1]==.1f&&core.position()==2);
    assert(core.commands.push({Action::pause}));core.process(inputs,2,l,r,2,48000);assert(l[0]==0&&core.position()==2);
    assert(core.commands.push({Action::seek,4}));assert(core.commands.push({Action::play}));core.process(inputs,2,l,r,4,48000);assert(l[0]==.5f&&l[1]==.6f&&l[2]==0&&core.position()==6);
    std::cout<<"PASS transport and end padding\n";
    Core capture(source(),1,8,4);assert(capture.commands.push({Action::record}));capture.process(inputs,2,l,r,2,48000);assert(l[0]==0&&r[1]==0);
    assert(capture.commands.push({Action::seek,3}));assert(capture.commands.push({Action::play}));capture.process(inputs,2,l,r,2,48000);assert(l[0]==.1f&&capture.rejectedCommands()==1);
    assert(capture.commands.push({Action::finish}));capture.process(inputs,2,l,r,2,48000);assert(capture.state()==Take::finished);
    assert((capture.takeAfterStop()==std::vector<float>{.7f,-.2f,.7f,-.2f}));assert(capture.commands.push({Action::record}));capture.process(inputs,2,l,r,2,48000);assert(capture.rejectedCommands()==2&&capture.takeAfterStop().size()==4);
    std::cout<<"PASS explicit capture, no monitoring and immutable finalized take\n";
    Core alias(source(),0,4,4);float shared[2]{.4f,-.5f};const float* aliased[]{shared};
    assert(alias.commands.push({Action::record}));alias.process(aliased,1,shared,r,2,48000);
    assert(alias.commands.push({Action::finish}));alias.process(aliased,1,shared,r,2,48000);
    assert((alias.takeAfterStop()==std::vector<float>{.4f,-.5f})&&shared[0]==0);
    std::cout<<"PASS in-place input captured before output clear\n";
    Core full(source(),1,3,4);assert(full.commands.push({Action::record}));full.process(inputs,2,l,r,4,48000);assert(full.state()==Take::full&&full.takeAfterStop().size()==3);
    std::cout<<"PASS capacity boundary preserves exact prefix\n";
    Core interrupted(source(),1,8,4);assert(interrupted.commands.push({Action::record}));assert(interrupted.commands.push({Action::play}));interrupted.process(inputs,2,l,r,2,48000);
    interrupted.process(inputs,2,l,r,2,48000,false);assert(interrupted.failed()&&interrupted.state()==Take::interrupted&&l[0]==0&&r[1]==0&&interrupted.takeAfterStop().size()==2);
    assert(interrupted.commands.push({Action::play}));interrupted.process(inputs,2,l,r,2,48000);assert(l[0]==0&&interrupted.position()==2);
    std::cout<<"PASS disconnect preserves prefix and latches mute\n";
    for(int kind=0;kind<3;++kind){Core bad(source(),1,8,4);assert(bad.commands.push({Action::record}));bad.process(inputs,2,l,r,2,48000);float invalid[2]{0,std::numeric_limits<float>::quiet_NaN()};const float* broken[]{nullptr,invalid};bad.process(kind==0?nullptr:broken,2,l,r,2,kind==2?44100:48000);assert(bad.failed()&&bad.takeAfterStop().size()==2&&l[0]==0);}
    std::cout<<"PASS missing input, invalid sample and changed rate\n";
    Core oversize(source(),1,8,2);oversize.process(inputs,2,l,r,4,48000);assert(oversize.failed()&&l[3]==0);
    try{Core invalid(source(),64,8,4);assert(false);}catch(const std::invalid_argument&){}
    auto loud=source();loud.clips[0].left=4;Core safe(std::move(loud),1,8,4);assert(safe.commands.push({Action::play}));safe.process(inputs,2,l,r,4,48000);assert(l[3]==1.f);
    std::cout<<"PASS block bounds, invalid settings and output clamp\n";
}
