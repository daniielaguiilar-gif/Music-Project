// Device-independent C ABI for preparing a pinned arrangement and processing test blocks.
// Command producer and processing owner may run separately; copy/destroy require quiescence.
// No hardware backend.
#include "control.hpp"
#include <cstring>
#if defined(_WIN32)
#define MP_EXPORT extern "C" __declspec(dllexport)
#else
#define MP_EXPORT extern "C" __attribute__((visibility("default")))
#endif
struct Source { const char* revision; const float* samples; std::uint32_t length; };
struct Placement { std::uint32_t media; std::int64_t source,length,position; float left,right; };
using Core = mp::io::Controlled;
struct NativeStatus { std::int64_t position; std::uint64_t captured; std::uint32_t rejected,discarded; std::int32_t take,playing,failed; };
using mp::io::Action;
static Core* prepare(const char* context,const Source* sources,std::uint32_t ns,
                           const Placement* clips,std::uint32_t nc,std::uint32_t capacity, int rate,
                           const std::uint32_t* routes, std::uint32_t tracks, std::int64_t end) noexcept {
    try {
        if (rate != 44100 && rate != 48000) return nullptr;
        const auto limit = static_cast<std::uint32_t>(rate * 30);
        if(!context||std::strlen(context)!=64||ns>32||nc>128||(ns&&!sources)||(nc&&!clips)||!capacity||capacity>limit)return nullptr;
        if(tracks>16||end<0||end>limit||(tracks&&nc&&!routes))return nullptr;
        mp::Session s{rate,context,{}, {},tracks,end};
        for(std::uint32_t i=0;i<ns;++i){const auto& m=sources[i];
            if(!m.revision||std::strlen(m.revision)!=64||!m.samples||!m.length||m.length>limit)return nullptr;
            s.media.push_back({m.revision,{m.samples,m.samples+m.length}});
        }
        for(std::uint32_t i=0;i<nc;++i){const auto& c=clips[i];
            if(c.length<=0||c.length>limit||c.position<0||c.position>limit-c.length)return nullptr;
            s.clips.push_back({c.media,c.source,c.length,c.position,c.left,c.right,routes?routes[i]:0});
        }
        return new Core(std::move(s),0,capacity,4096);
    }catch(...){return nullptr;}
}
MP_EXPORT Core* mp_prepare_rate(const char* context,const Source* sources,std::uint32_t ns,
                           const Placement* clips,std::uint32_t nc,std::uint32_t capacity,int rate) noexcept {
    return prepare(context,sources,ns,clips,nc,capacity,rate,nullptr,0,0);
}
MP_EXPORT Core* mp_prepare_graph(const char* context,const Source* sources,std::uint32_t ns,
                           const Placement* clips,std::uint32_t nc,std::uint32_t capacity,int rate,
                           const std::uint32_t* routes,std::uint32_t tracks,std::int64_t end) noexcept {
    return prepare(context,sources,ns,clips,nc,capacity,rate,routes,tracks,end);
}
MP_EXPORT int mp_track_effect(Core* c,unsigned track,unsigned slot,int kind,float value,int bypass,int setup) noexcept {
    if(!c)return 0;
    mp::io::Command command{Action::effect,track,slot,kind,value,bypass?1.f:0.f};
    return setup ? c->configure(command) : c->submit(command);
}
MP_EXPORT int mp_track_mix(Core* c,unsigned track,float left,float right,int setup) noexcept {
    if(!c)return 0;
    mp::io::Command command{Action::mix,track,0,0,left,right};
    return setup ? c->configure(command) : c->submit(command);
}
MP_EXPORT int mp_track_peaks(Core* c,unsigned track,float* input,float* output) noexcept {
    if(!c||!input||!output)return 0;
    auto peaks=c->peaks(track);
    *input=peaks.first;
    *output=peaks.second;
    return 1;
}
MP_EXPORT Core* mp_prepare(const char* context, const Source* sources, std::uint32_t ns,
                           const Placement* clips, std::uint32_t nc, std::uint32_t capacity) noexcept {
    return mp_prepare_rate(context, sources, ns, clips, nc, capacity, 48000);
}
MP_EXPORT float mp_track_compressor_gain(Core* c,unsigned track) noexcept {
    return c ? c->compressorGain(track) : 1.f;
}
MP_EXPORT void mp_destroy(Core* c) noexcept {delete c;}
MP_EXPORT int mp_command(Core* c,int action,std::int64_t value) noexcept {
    if(!c||action<0||action>5)return 0;
    return c->submit({static_cast<Action>(action),value})?1:0;
}
MP_EXPORT int mp_process(Core* c,const float* input,float* l,float* r,std::uint32_t n,int connected) noexcept {
    if(!c||!l||!r||l==r||n>4096)return 0;
    const float* channels[]{input};
    c->process(channels,input?1:0,l,r,n,c->sampleRate(),connected!=0);
    mp::io::Status s;return c->read(s)&&!s.failed?1:0;
}
// Offline only. Preserve out-of-range samples for the WAV clipping report.
MP_EXPORT int mp_render_block(Core* c,float* l,float* r,std::uint32_t n) noexcept {
    if(!c||!l||!r||l==r||!n||n>4096)return 0;
    c->process(nullptr,0,l,r,n,c->sampleRate(),true,false);
    mp::io::Status status;
    return c->read(status)&&!status.failed?1:0;
}
MP_EXPORT int mp_read_status(Core* c,NativeStatus* out) noexcept {
    mp::io::Status s;
    if(!c||!out||!c->read(s))return 0;
    *out={s.position,static_cast<std::uint64_t>(s.captured),s.rejected,s.discarded,static_cast<std::int32_t>(s.take),s.playing?1:0,s.failed?1:0};return 1;
}
MP_EXPORT std::int64_t mp_position(Core* c) noexcept {NativeStatus s{};return mp_read_status(c,&s)?s.position:-1;}
MP_EXPORT int mp_take_state(Core* c) noexcept {NativeStatus s{};return mp_read_status(c,&s)?s.take:-1;}
MP_EXPORT unsigned mp_rejected(Core* c) noexcept {NativeStatus s{};return mp_read_status(c,&s)?s.rejected:0;}
MP_EXPORT int mp_stop_pending(Core* c) noexcept {return c&&c->stopPending()?1:0;}
MP_EXPORT void mp_disconnect_quiesced(Core* c) noexcept {if(c)c->disconnectAfterQuiescence();}
MP_EXPORT std::uint32_t mp_copy_published(Core* c, float* out, std::uint32_t offset,
                                          std::uint32_t limit) noexcept {
    return c && out ? static_cast<std::uint32_t>(c->copyPublished(out, offset, limit)) : 0;
}
// Off processing thread, after finalization only. Query size with output=nullptr.
MP_EXPORT std::int64_t mp_copy_take(Core* c,float* output,std::uint32_t capacity) noexcept {
    try {
        if(!c)return -1;
        auto take=c->takeAfterStop();
        if(output){if(capacity<take.size())return -1;std::copy(take.begin(),take.end(),output);}
        return static_cast<std::int64_t>(take.size());
    }catch(...){return -1;}
}
