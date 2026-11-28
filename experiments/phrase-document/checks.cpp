#include "document.hpp"
#include <cassert>
#include <fstream>
#include <iostream>
#include <iterator>
using namespace mp;
using namespace mp::events;
static PhraseDocument fixture(){
    Recorder r("session without project");Typing t;Tick tick=13;
    auto emit=[&](NoteEvent e){assert(r.input(1,e,tick));};t.setActive(true,emit);
    assert(t.down('A',false,false,false,emit));tick=254;assert(t.up('A',emit));
    auto raw=r.finish(3840);
    return {"phrase-1","revision-2","revision-1","kit-A",3840,120,quantize(raw,240,100)};
}
template<class F>void rejects(F f){bool caught=false;try{f();}catch(const std::invalid_argument&){caught=true;}catch(const std::length_error&){caught=true;}assert(caught);}
int main(int argc,char** argv){
    auto d=fixture();auto bytes=encodeDocument(d);
    if(argc==3&&std::string(argv[1])=="write"){
        std::ofstream out(argv[2],std::ios::binary|std::ios::trunc);out<<bytes;out.close();return out?0:1;
    }
    if(argc==3&&std::string(argv[1])=="read"){
        std::ifstream in(argv[2],std::ios::binary);if(!in)return 1;
        std::string actual;char c;while(in.get(c)){if(actual.size()>=maxDocumentBytes)return 1;actual+=c;}
        assert(in.eof()&&encodeDocument(decodeDocument(actual))==bytes);std::cout<<"PASS separate process file reopen\n";return 0;
    }
    assert(argc==1);
    auto loaded=decodeDocument(bytes);
    assert(encodeDocument(loaded)==bytes&&loaded.phrase.context==d.phrase.context&&loaded.id=="phrase-1"&&loaded.parent=="revision-1");
    std::cout<<"PASS deterministic versioned phrase round trip\n";
    assert(loaded.phrase.notes[0].start==0&&loaded.phrase.raw[0].tick==13&&loaded.phrase.raw[1].tick==254&&loaded.phrase.notes[0].duration==241&&loaded.length==3840);
    std::cout<<"PASS raw timing and edited notes coexist; trailing silence retained\n";
    auto fork=loaded;fork.parent=loaded.revision;fork.revision="revision-3";fork.instrumentRevision="kit-B";fork.phrase.notes[0].pitch=67;
    assert(decodeDocument(encodeDocument(fork)).instrumentRevision=="kit-B"&&loaded.instrumentRevision=="kit-A"&&loaded.phrase.notes[0].pitch==60&&encodeDocument(loaded)==bytes);
    std::cout<<"PASS independent phrase fork and instrument binding\n";
    Sampler sample{"source-rev","origin-session",std::vector<float>(1000,.125f),1,60};Player first(sample,d.phrase,d.bpm,48000),second(sample,loaded.phrase,loaded.bpm,48000);float a[1024],b[1024];first.render(a,1024);second.render(b,1024);for(int i=0;i<1024;++i)assert(a[i]==b[i]);assert(a[0]!=0);
    std::cout<<"PASS reopened phrase renders identical sample data\n";
    rejects([&]{decodeDocument(bytes.substr(0,bytes.size()/2));});rejects([&]{decodeDocument(bytes+"junk");});rejects([&]{decodeDocument("MPPHRASE 2\n");});rejects([&]{decodeDocument(std::string(maxDocumentBytes+1,'x'));});
    std::cout<<"PASS corrupt, oversized and unknown-version documents rejected\n";
    rejects([&]{auto x=d;x.phrase.notes.push_back(x.phrase.notes[0]);encodeDocument(x);});rejects([&]{auto x=d;x.length=10;encodeDocument(x);});rejects([&]{auto x=d;x.parent=x.revision;encodeDocument(x);});
    std::cout<<"PASS invalid identities and ranges rejected\n";
    rejects([&]{auto x=d;x.phrase.raw[1].event.note=61;encodeDocument(x);});rejects([&]{auto x=d;x.phrase.closedHeld=true;encodeDocument(x);});
    Recorder r("session");assert(r.input(0,{NoteEvent::Kind::on,0,60,96},10));auto p=r.finish(960);PhraseDocument held{"p","v","","",960,120,p};assert(decodeDocument(encodeDocument(held)).phrase.closedHeld);
    std::cout<<"PASS original event validation and explicit stop closure\n";
}
