// Audio-only offline adapter for the existing native block mixer.
#include "../native-session/engine.hpp"
#include <array>
#include <fstream>
#include <iostream>
#include <locale>

int main(int argc,char** argv){try{
    if(argc!=3)throw std::invalid_argument("expected manifest and output path");
    std::ifstream in(argv[1]);in.imbue(std::locale::classic());
    int rate,mediaCount,clipCount;mp::Frame count;
    if(!(in>>rate>>mediaCount>>clipCount>>count)||rate!=48000||mediaCount<0||mediaCount>32||clipCount<0||clipCount>128||count<0||count>rate*30)throw std::invalid_argument("invalid manifest header");
    mp::Session session{rate,"audio-arrangement",{}, {}};
    for(int m=0;m<mediaCount;++m){
        int n;if(!(in>>n)||n<1||n>rate*30)throw std::invalid_argument("invalid media length");
        mp::Media media{std::to_string(m),{}};media.mono.reserve(std::size_t(n));
        for(int i=0;i<n;++i){int value;if(!(in>>value)||value< -32768||value>32767)throw std::invalid_argument("invalid sample");media.mono.push_back(value/32768.f);}
        session.media.push_back(std::move(media));
    }
    for(int c=0;c<clipCount;++c){mp::Clip clip{};if(!(in>>clip.media>>clip.source>>clip.length>>clip.position>>clip.left>>clip.right))throw std::invalid_argument("invalid placement");session.clips.push_back(clip);}
    in>>std::ws;if(!in.eof())throw std::invalid_argument("trailing manifest data");
    mp::Engine engine(std::move(session));if(engine.duration()>count)throw std::invalid_argument("render truncates arrangement");
    std::ofstream out(argv[2],std::ios::binary|std::ios::trunc);if(!out)throw std::runtime_error("output open failed");
    engine.command("transport.play");std::array<float,256> l{},r{};std::size_t clipped=0;
    auto write=[&](float v){if(v< -1.f||v>32767.f/32768.f)++clipped;int n=int(std::lround(std::clamp(v,-1.f,32767.f/32768.f)*32768));unsigned u=unsigned(n)&65535u;out.put(char(u&255));out.put(char(u>>8));};
    for(mp::Frame p=0;p<count;){auto n=std::size_t(std::min<mp::Frame>(256,count-p));engine.pull(l.data(),r.data(),n);for(std::size_t i=0;i<n;++i){write(l[i]);write(r[i]);}p+=mp::Frame(n);}
    out.close();if(!out)throw std::runtime_error("output write failed");std::cout<<clipped<<'\n';return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
