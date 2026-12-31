// SPDX-License-Identifier: GPL-2.0-or-later
// Local PCSG00829 01.00 language module. Uses the 0.1.6 frontend ABI.
// Install only the data in the matched PSB. No archive, save or VM code edits.
#define KBO_LANGUAGE
#include "english.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <string>
#include <vector>

namespace {
using U = uint32_t;
using Bytes = std::vector<unsigned char>;
struct View { U base, data, offsets, text, end; };
struct Copy { U from, to, length; };
struct Edit { U pos, width, before, after; };
struct Header {
    U nameSize, offset, head, size, englishHead, bytes, copies, edits, redirect, probe;
    uint64_t tag;
};
static_assert(sizeof(Header)==48 && sizeof(View)==20 && sizeof(Edit)==16 && sizeof(Copy)==12);
struct Entry {
    Header h;
    std::string name;
    Bytes text;
    std::vector<Copy> copies;
    std::vector<Edit> edits;
};
using Key = std::array<U,3>;
using Rules = std::map<Key,std::vector<Entry>>;

Rules language(){
    std::ifstream file("KboEnglish.dat",std::ios::binary);
    auto read=[&](void* out,size_t n){
        if(n && !file.read(static_cast<char*>(out),n))throw 1;
    };
    Rules tables;
    try {
        char id[8]; U count;
        read(id,8); read(&count,4);
        if(memcmp(id,"KBO829E1",8) || !count || count>512)return {};
        for(U i=0;i<count;++i){
            Entry e{};
            auto& h=e.h;
            read(&h,sizeof h);
            if(!h.nameSize || h.nameSize>64 || h.offset<12 || h.offset>3000000 ||
               h.size<4 || h.size>300000 || h.head>=h.size || h.head<3 ||
               h.bytes<4 || h.bytes>300000 || h.englishHead<3 || h.englishHead>=h.bytes ||
               h.edits>10000 || h.copies>10000 || h.probe>std::min(h.size,h.bytes) || h.redirect>1 ||
               (h.redirect ? h.bytes>8192 : h.bytes>h.size))return {};
            e.name.resize(h.nameSize);
            e.text.resize(h.bytes);
            e.copies.resize(h.copies);
            e.edits.resize(h.edits);
            read(e.name.data(),h.nameSize);read(e.text.data(),h.bytes);
            read(e.copies.data(),h.copies*sizeof(Copy));
            read(e.edits.data(),h.edits*sizeof(Edit));
            if(h.redirect && e.name!="scenario149")return {};
            U last=h.englishHead;
            for(auto c:e.copies){
                if(c.from<h.head || c.from>=h.size || c.length>h.size-c.from ||
                   c.to<last || c.to>=h.bytes || c.length>h.bytes-c.to)return {};
                last=c.to+c.length;
            }
            last=0;
            for(auto d:e.edits){
                if(!d.width || d.width>3 || d.pos<last || d.pos>=h.offset ||
                   d.width>h.offset-d.pos || d.before>=(1u<<(8*d.width)) ||
                   d.after>=(1u<<(8*d.width)))return {};
                last=d.pos+d.width;
            }
            tables[{h.offset,h.head,h.size}].push_back(std::move(e));
        }
        if(file.peek()!=std::char_traits<char>::eof())return {};
    }catch(...){return {};}
    return tables;
}

uint64_t fingerprint(const Bytes& data){
    uint64_t h=14695981039346656037ULL;
    for(auto v:data)h=(h^v)*1099511628211ULL;
    return h;
}

struct Match {
    U owner, length;
    std::array<U,10> expected;
    bool same(KboGuest& g)const{
        std::array<U,10> now{};
        return g.read(g.mem,now.data(),owner,length) && !memcmp(expected.data(),now.data(),length);
    }
};

void apply(KboGuest& g,const std::vector<Entry>& candidates,U base,const Match& match){
    const auto& first=candidates.front();
    const auto& h=first.h;
    const U total=h.offset+h.size;
    if(base<0x81800000 || base>0x90000000-total)return;
    if(h.redirect && match.length!=sizeof(View))return;
    if(!h.redirect && candidates.size()==1 && h.probe){
        unsigned char probe;
        if(!g.read(g.mem,&probe,base+h.offset+h.probe-1,1) || probe==first.text[h.probe-1])return;
    }
    Bytes old(total);
    if(!g.read(g.mem,old.data(),base,total))return;
    const auto tag=fingerprint(old);
    auto it=std::find_if(candidates.begin(),candidates.end(),[&](const Entry& e){return e.h.tag==tag;});
    if(it==candidates.end())return;
    const auto& e=*it;
    const auto& meta=e.h;
    Bytes text=e.text;
    for(auto c:e.copies)memcpy(text.data()+c.to,old.data()+meta.offset+c.from,c.length);
    U start=meta.offset;
    if(!e.edits.empty())start=e.edits.front().pos;
    Bytes changes(old.begin()+start,old.begin()+meta.offset);
    for(auto d:e.edits){
        if(memcmp(old.data()+d.pos,&d.before,d.width))return;
        memcpy(changes.data()+d.pos-start,&d.after,d.width);
    }
    if(!meta.redirect){
        changes.insert(changes.end(),text.begin(),text.end());
        changes.resize(total-start,0);
    }
    Bytes again(total);
    if(!match.same(g) || !g.read(g.mem,again.data(),base,total) || old!=again)return;
    if(meta.redirect){
        // The actor map needs more aliases than its original storage permits.
        // Publish the expanded string table before making the new IDs visible.
        if(!g.translation)g.translation=g.reserve(g.mem,8192);
        if(!g.translation || !g.write(g.mem,g.translation,text.data(),meta.bytes))return;
        Bytes check(meta.bytes);
        if(!g.read(g.mem,check.data(),g.translation,meta.bytes) || check!=text || !match.same(g))return;
        U pair[2]={g.translation,g.translation+meta.englishHead};
        if(!g.write(g.mem,match.owner+8,pair,sizeof pair))return;
        if(!g.write(g.mem,base+start,changes.data(),U(changes.size()))){
            U current[2];
            if(g.read(g.mem,current,match.owner+8,sizeof current) && !memcmp(pair,current,sizeof pair))
                g.write(g.mem,match.owner+8,match.expected.data()+2,sizeof pair);
            return;
        }
    }else if(!g.write(g.mem,base+start,changes.data(),U(changes.size())))return;
    g.last_match=match.owner;
    if(auto log=fopen("kbo-local.log","a")){
        fprintf(log,"English %s frame %llu data %08x size %u\n",e.name.c_str(),g.frame,base,meta.bytes);
        fclose(log);
    }
}

void visit(KboGuest& g,const Rules& tables,U address,U n,bool descriptors){
    thread_local Bytes data(0x80000+40);
    if(n>data.size()-40 || !g.read(g.mem,data.data(),address,n+40))return;
    for(U i=0;i<n;i+=4){
        const auto p=data.data()+i;
        if(p[0]=='P' && !memcmp(p,"PSB\0",4)){
            Match owner{address+i,40,{}};
            auto& f=owner.expected;
            memcpy(f.data(),p,40);
            if((f[3]!=40 && f[3]!=44) || f[9]<=f[3] || f[9]>=f[4] || f[4]>=f[5] ||
                f[5]>=f[6] || f[6]>3300000)continue;
            auto hit=tables.find({f[4]-f[3],f[5]-f[4],f[6]-f[4]});
            if(hit!=tables.end() && !hit->second.front().h.redirect)
                apply(g,hit->second,address+i+f[3],owner);
        }else if(descriptors && p[3]>=0x81 && p[3]<0x90 && p[0]==p[4]){
            View v;
            memcpy(&v,p,sizeof v);
            if(v.base!=v.data || v.offsets<=v.base || v.text<=v.offsets || v.end<=v.text)continue;
            auto hit=tables.find({v.offsets-v.base,v.text-v.offsets,v.end-v.offsets});
            if(hit==tables.end())continue;
            Match owner{address+i,sizeof v,{}};
            memcpy(owner.expected.data(),p,sizeof v);
            apply(g,hit->second,v.base,owner);
        }
    }
}
}

#include "english_names.hpp"

void kbo_english(KboGuest *g){
    static const Rules data=language();
    static NameEntry names;
    if(g)names.tick(*g);
    if(!g || data.empty())return;
    if(g->frame<=5000){
        visit(*g,data,0x8c48f000,0xfc0,false);
        for(U a=0x8c080000;a<0x8c100000;a+=0x40000)visit(*g,data,a,0x40000,false);
        for(U a=0x8c440000;a<0x8c500000;a+=0x10000)visit(*g,data,a,0x10000,false);
        for(U a=0x89800000;a<0x89a00000;a+=0x10000)visit(*g,data,a,0x10000,false);
    }
    if(g->frame<150)return;
    for(U a:{0x8cb00000u,0x8cb80000u,0x8cc00000u,0x8d100000u,0x8d180000u,0x8d700000u,0x8d780000u})
        visit(*g,data,a,a==0x8d780000u?0x3ff00u:0x80000u,true);
    for(U i=0;i<4;++i){
        U slot=U((4*g->frame+i)%18);
        U a=0x8ce00000+slot*0x80000;
        if(a!=0x8d100000 && a!=0x8d180000)visit(*g,data,a,0x80000,true);
    }
}
