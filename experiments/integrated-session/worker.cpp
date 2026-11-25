#include "../phrase-document/document.hpp"
#include <fstream>
#include <iostream>
#include <iterator>
using namespace mp;
using namespace mp::events;
namespace {
std::string read(const char* path,std::size_t limit) {
    std::ifstream f(path,std::ios::binary);if(!f)throw std::runtime_error("cannot read input");
    std::string s;char c;while(f.get(c)){if(s.size()>=limit)throw std::length_error("input too large");s+=c;}
    if(!f.eof())throw std::runtime_error("read failed");
    return s;
}
void write(const char* path,const std::string& data) {
    std::ofstream f(path,std::ios::binary|std::ios::trunc);f.write(data.data(),std::streamsize(data.size()));f.close();if(!f)throw std::runtime_error("write failed");
}
long long integer(const char* s){std::size_t n=0;auto x=std::stoll(s,&n);if(n!=std::string(s).size())throw std::invalid_argument("invalid integer");return x;}
int narrow(const char* s,int lo,int hi){auto x=integer(s);if(x<lo||x>hi)throw std::invalid_argument("integer out of bounds");return int(x);}
std::vector<float> pcm(const std::string& bytes){
    if(bytes.empty()||bytes.size()%2)throw std::invalid_argument("invalid PCM16 source");
    std::vector<float> out;out.reserve(bytes.size()/2);
    for(std::size_t i=0;i<bytes.size();i+=2){int n=static_cast<unsigned char>(bytes[i])+256*static_cast<unsigned char>(bytes[i+1]);if(n>=32768)n-=65536;out.push_back(n/32768.f);}return out;
}
void append(std::string& s,float v){int n=int(std::lround(std::clamp(v,-1.f,32767.f/32768.f)*32768));unsigned u=unsigned(n)&65535u;s+=char(u&255);s+=char(u>>8);}
}
int main(int argc,char** argv){try{
    if(argc==2&&std::string(argv[1])=="help"){std::cout<<"Offline session worker: capture, edit, render. No audio device opened.\n";return 0;}
    if(argc<2)throw std::invalid_argument("missing command");
    std::string mode=argv[1];
    if(mode=="capture"&&argc==10){
        // capture script context phrase-id revision instrument length bpm output
        auto length=integer(argv[7]);int bpm=narrow(argv[8],20,400);if(length<=0||length>maxTick)throw std::invalid_argument("invalid span");
        Recorder r(argv[3]);Typing typing;Tick tick=0,last=0;
        auto emit=[&](NoteEvent e){if(!r.input(1,e,tick))throw std::invalid_argument("invalid captured note event");};typing.setActive(true,emit);
        std::istringstream input(read(argv[2],256*1024));std::string line;
        while(std::getline(input,line)){if(line.empty())continue;std::istringstream row(line);std::string op,key,extra;
            if(!(row>>tick>>op>>key)||row>>extra||key.size()!=1||tick<last||tick>=length)throw std::invalid_argument("invalid input script");
            last=tick;
            if(op=="down"){if(!typing.down(key[0],false,false,false,emit))throw std::invalid_argument("unmapped typing key");}
            else if(op=="up"){if(!typing.up(key[0],emit))throw std::invalid_argument("unmatched release");}
            else throw std::invalid_argument("invalid input action");
        }
        PhraseDocument d{argv[4],argv[5],"",argv[6],length,bpm,r.finish(length)};write(argv[9],encodeDocument(d));return 0;
    }
    if(mode=="edit"&&argc==8){auto d=decodeDocument(read(argv[2],maxDocumentBytes));d.parent=d.revision;d.revision=argv[3];d.instrumentRevision=argv[4];d.phrase=quantize(d.phrase,integer(argv[5]),narrow(argv[6],0,100));write(argv[7],encodeDocument(d));return 0;}
    if(mode=="render"&&argc==9){
        // render document pcm16 origin instrument offset length output
        auto d=decodeDocument(read(argv[2],maxDocumentBytes));if(d.instrumentRevision!=argv[5])throw std::invalid_argument("instrument reference mismatch");
        auto samples=pcm(read(argv[3],48000*2*30));auto offset=integer(argv[6]),length=integer(argv[7]);
        if(offset<0||length<1||offset>Frame(samples.size())||length>Frame(samples.size())-offset)throw std::invalid_argument("invalid source region");
        Engine origin({48000,argv[4],{{argv[5],std::move(samples)}},{{0,offset,length,0,0.25f,0.25f}}});auto instrument=openSampler(origin,0);instrument.gain=0.125f;
        Frame count=frameAt(d.length,d.bpm,48000);if(count>48000*30)throw std::length_error("render exceeds 30 seconds");
        Player player(instrument,d.phrase,d.bpm,48000);origin.command("transport.play");std::array<float,256> l{},r{},m{};std::string out;out.reserve(std::size_t(count)*4);
        for(Frame pos=0;pos<count;){auto n=std::size_t(std::min<Frame>(256,count-pos));origin.pull(l.data(),r.data(),n);player.render(m.data(),n);for(std::size_t i=0;i<n;++i){append(out,l[i]+m[i]);append(out,r[i]+m[i]);}pos+=Frame(n);}
        if(player.droppedVoice())throw std::runtime_error("sample voice capacity exceeded");
        write(argv[8],out);return 0;
    }
    throw std::invalid_argument("invalid command arguments");
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
