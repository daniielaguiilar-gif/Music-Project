#include "core.hpp"
#include <cstring>
#include <fstream>
#include <iostream>
// Generated audio fixture only. File serialization occurs after processing stops.
int main(int argc,char** argv){
    if(argc!=2)return 1;
    static_assert(sizeof(float)==4&&std::numeric_limits<float>::is_iec559);
    mp::io::Core core({48000,"generated-session",{},{}},0,8,4);
    float input[]{.1234567f,-.2345678f,.5f,-1.f},l[4]{},r[4]{};
    const float* channels[]{input};
    if(!core.commands.push({mp::io::Action::record}))return 1;
    core.process(channels,1,l,r,4,48000);
    core.process(channels,1,l,r,4,48000,false);
    if(core.state()!=mp::io::Take::interrupted)return 1;
    auto take=core.takeAfterStop();
    // IEEE float WAV: exact little-endian sample bits, not a PCM16 conversion.
    std::ofstream out(argv[1],std::ios::binary|std::ios::trunc);
    auto u32=[&](std::uint32_t v){for(int i=0;i<4;++i)out.put(char((v>>(8*i))&255));};
    auto u16=[&](unsigned v){out.put(char(v&255));out.put(char((v>>8)&255));};
    out.write("RIFF",4);u32(48+std::uint32_t(take.size()*4));out.write("WAVEfmt ",8);u32(16);
    u16(3);u16(1);u32(48000);u32(48000*4);u16(4);u16(32);
    out.write("fact",4);u32(4);u32(std::uint32_t(take.size()));out.write("data",4);u32(std::uint32_t(take.size()*4));
    for(float v:take){std::uint32_t bits;std::memcpy(&bits,&v,4);u32(bits);}
    out.close();if(!out)return 1;
    std::cout<<"interrupted "<<take.size()<<'\n';return 0;
}
