// SPDX-License-Identifier: GPL-2.0-or-later
// PCSG00829 01.00. Replace only a validated live scene's text lookup pair.
#define KBO_LANGUAGE
#include "english.hpp"
#include <cstdio>
#include <cstring>
#include <vector>
#include <string>
#include <algorithm>
#include <array>
namespace {
struct Translation {
    const char* id;
    uint32_t delta, header, bytes, count;
    uint64_t fingerprint;
    const char *const *strings;
};
#include "scene.inc"
constexpr uint32_t capacity = 65536;
struct Pair { uint32_t offsets, text; };
struct SceneView {
    uint32_t origin, data;
    Pair strings;
    uint32_t end;
};
static_assert(sizeof(SceneView)==20);

bool localize(KboGuest &g,uint32_t field, const Translation &tr, uint32_t index) {
    const auto header=tr.header, span=tr.bytes, prefix=header-2*tr.count;
    SceneView v{};
    if (!g.read(g.mem,&v,field-8,sizeof v) || v.origin!=v.data ||
        v.data<0x81800000 || v.data>=0x90000000 ||
        v.strings.offsets-v.data!=tr.delta ||
        v.strings.text-v.strings.offsets!=header || v.end-v.strings.offsets!=span)
        return false;
    std::vector<unsigned char> old(span);
    if (!g.read(g.mem,old.data(),v.strings.offsets,span)) return false;
    uint64_t tag=14695981039346656037ULL;
    for (auto c:old) tag=(tag^c)*1099511628211ULL;
    if (tag!=tr.fingerprint) return false;
    std::vector<unsigned char> out(old.begin(),old.begin()+header);
    unsigned cursor=header;
    for (uint32_t i=0;i<tr.count;++i) {
        uint16_t offset;
        memcpy(&offset,&old[prefix+2*i],2);
        if (offset+header!=cursor || cursor>=span) return false;
        auto it=std::find(old.begin()+cursor,old.end(),0);
        if (it==old.end()) return false;
        if (out.size()>=capacity) return false;
        offset=uint16_t(out.size()-header);
        memcpy(&out[prefix+2*i],&offset,2);
        if (tr.strings[i]) {
            auto s=tr.strings[i];
            out.insert(out.end(),s,s+strlen(s)+1);
        } else out.insert(out.end(),old.begin()+cursor,it+1);
        cursor=uint32_t(it-old.begin())+1;
    }
    if (cursor!=span || out.size()>capacity) return false;
    if (!g.translation) g.translation=g.reserve(g.mem,capacity*uint32_t(std::size(translations)));
    if (!g.translation) return false;
    const uint32_t dst=g.translation+index*capacity;
    Pair new_pair{dst,dst+header};
    std::vector<unsigned char> check(out.size());
    SceneView again{};
    if (!g.write(g.mem,dst,out.data(),uint32_t(out.size())) ||
        !g.read(g.mem,check.data(),dst,uint32_t(check.size())) || check!=out ||
        !g.read(g.mem,&again,field-8,sizeof again) || memcmp(&again,&v,sizeof v) ||
        !g.write(g.mem,field,&new_pair,sizeof new_pair)) return false;
    g.last_match=field;
    if (auto f=std::fopen("kbo-local.log","a")) {
        fprintf(f,"English scenario/1_04_04_%s.ks.scn frame %llu table %08x -> %08x bytes %zu\n",tr.id,g.frame,field,dst,out.size());
        fclose(f);
    }
    return true;
}
}
static void visit(KboGuest *g,uint32_t addr,uint32_t limit) {
    // The parent map and a destination can coexist. Never reuse a scene's
    // translated storage for a different scene, even if a descriptor goes away.
    constexpr uint32_t start=0x8cf00000, end=0x8d7c0000, block=0x100000;
    thread_local std::vector<char> buf(block+sizeof(SceneView));

    const auto n=std::min(limit-addr,uint32_t(buf.size()));
    if (!g->read(g->mem,buf.data(),addr,n)) return;
    for (uint32_t i=0;i+sizeof(SceneView)<=n;i+=4) {
        SceneView v;
        memcpy(&v,buf.data()+i,sizeof v);
        if (v.origin!=v.data || v.data<start || v.data>=end ||
            v.strings.offsets<=v.data || v.end>end || v.strings.text<=v.strings.offsets) continue;
        for (uint32_t j=0;j<std::size(translations);++j) {
            auto &tr=translations[j];
            if (v.strings.offsets-v.data==tr.delta && v.strings.text-v.strings.offsets==tr.header &&
                v.end-v.strings.offsets==tr.bytes) {
                localize(*g,addr+i+8,tr,j);
                break;
            }
        }
    }
}


void kbo_english(KboGuest *g) {
    // Repeated Extras replays may place the descriptor in a smaller arena
    // while the associated strings still live in the main scenario heap.
    visit(g,0x8cf00000+uint32_t(g->frame%9)*0x100000,0x8d7c0000);
    uint32_t aux=0x8cb00000+uint32_t(g->frame%4)*0x44000;
    visit(g,aux,std::min(0x8cc10000u,aux+0x44000u+uint32_t(sizeof(SceneView))));
}
