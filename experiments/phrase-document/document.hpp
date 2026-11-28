#pragma once
#include "../musical-events/events.hpp"
#include <iomanip>
#include <locale>
#include <sstream>
#include <set>

namespace mp::events {
// Candidate exchange record, not the final project schema or a database.
struct PhraseDocument {
    std::string id, revision, parent, instrumentRevision;
    Tick length;
    int bpm;
    Phrase phrase;
};
constexpr std::size_t maxDocumentBytes=4*1024*1024, maxDocumentNotes=10000, maxDocumentRaw=20000;
inline bool validToken(const std::string& s,bool optional=false) {
    return (optional||!s.empty()) && s.size()<=256 && std::none_of(s.begin(),s.end(),[](unsigned char c){return c<32||c==127;});
}
inline void validate(const PhraseDocument& d) {
    if(!validToken(d.id)||!validToken(d.revision)||!validToken(d.parent,true)||d.revision==d.parent||
       !validToken(d.instrumentRevision,true)||!validToken(d.phrase.context)||d.length<=0||d.length>maxTick||
       d.bpm<20||d.bpm>400||d.phrase.notes.size()>maxDocumentNotes||d.phrase.raw.size()>maxDocumentRaw)
        throw std::invalid_argument("invalid phrase document metadata");
    std::set<int> ids;
    for(const auto& n:d.phrase.notes)
        if(!valid(n)||n.start+n.duration>d.length||!ids.insert(n.id).second)
            throw std::invalid_argument("invalid note, duplicate identity or phrase bounds");
    // Independently validate accepted original events; never infer raw timing from edited notes.
    Recorder raw(d.phrase.context);
    for(const auto& r:d.phrase.raw)
        if(r.tick>d.length||!raw.input(r.source,r.event,r.tick))
            throw std::invalid_argument("invalid raw event stream");
    auto original=raw.finish(d.length);
    if(original.closedHeld!=d.phrase.closedHeld)throw std::invalid_argument("raw closure mismatch");
}
inline std::string encodeDocument(const PhraseDocument& d) {
    validate(d);
    std::ostringstream o; o.imbue(std::locale::classic());
    o<<"MPPHRASE 1\n"<<std::quoted(d.id)<<' '<<std::quoted(d.revision)<<' '<<std::quoted(d.parent)<<' '
      <<std::quoted(d.instrumentRevision)<<' '<<std::quoted(d.phrase.context)<<'\n'
      <<d.length<<' '<<d.bpm<<' '<<int(d.phrase.closedHeld)<<' '<<d.phrase.notes.size()<<' '<<d.phrase.raw.size()<<'\n';
    for(const auto& n:d.phrase.notes)o<<n.id<<' '<<n.pitch<<' '<<n.velocity<<' '<<n.start<<' '<<n.duration<<'\n';
    for(const auto& r:d.phrase.raw)o<<r.source<<' '<<int(r.event.kind==NoteEvent::Kind::on)<<' '<<r.event.voice<<' '<<r.event.note<<' '<<r.event.velocity<<' '<<r.tick<<'\n';
    auto bytes=o.str();if(bytes.size()>maxDocumentBytes)throw std::length_error("document too large");return bytes;
}
inline PhraseDocument decodeDocument(const std::string& bytes) {
    if(bytes.size()>maxDocumentBytes)throw std::length_error("document too large");
    std::istringstream i(bytes);i.imbue(std::locale::classic());
    std::string magic;int version,closed;long long notes,raw;
    PhraseDocument d{};
    if(!(i>>magic>>version)||magic!="MPPHRASE"||version!=1)throw std::invalid_argument("unsupported document format");
    if(!(i>>std::quoted(d.id)>>std::quoted(d.revision)>>std::quoted(d.parent)>>std::quoted(d.instrumentRevision)>>std::quoted(d.phrase.context)
         >>d.length>>d.bpm>>closed>>notes>>raw)||closed<0||closed>1||notes<0||raw<0||
         notes>static_cast<long long>(maxDocumentNotes)||raw>static_cast<long long>(maxDocumentRaw))
        throw std::invalid_argument("invalid document header");
    d.phrase.closedHeld=closed!=0;
    for(long long j=0;j<notes;++j){Note n{};if(!(i>>n.id>>n.pitch>>n.velocity>>n.start>>n.duration))throw std::invalid_argument("truncated notes");d.phrase.notes.push_back(n);}
    for(long long j=0;j<raw;++j){Raw r{};int on;if(!(i>>r.source>>on>>r.event.voice>>r.event.note>>r.event.velocity>>r.tick)||on<0||on>1)throw std::invalid_argument("invalid raw event");r.event.kind=on?NoteEvent::Kind::on:NoteEvent::Kind::off;d.phrase.raw.push_back(r);}
    i>>std::ws;if(!i.eof())throw std::invalid_argument("trailing document data");
    validate(d);return d;
}
} // namespace mp::events
