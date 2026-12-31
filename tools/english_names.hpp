// SPDX-License-Identifier: GPL-2.0-or-later
// Replace the PCSG00829 player name functions with the versions assembled by
// name_script.py. Each closure in the script VM gets a pointer to a new
// function built in separate guest memory. The original function is left as is.
#pragma once
namespace {
struct NameStep { int32_t value; U code; bool copy; };
struct NamePatch {
    std::string source,name;
    U count,literals,stack;
    uint64_t tag;
    std::vector<std::string> strings;
    std::vector<NameStep> steps;
    U closure,built;
};
static_assert(sizeof(U)==4);

std::vector<NamePatch> name_patches(){
    std::ifstream file("KboNames.dat",std::ios::binary);
    auto read=[&](void* p,size_t n){if(n && !file.read(static_cast<char*>(p),n))throw 1;};
    std::vector<NamePatch> out;
    try{
        char id[8];U count;
        read(id,8);read(&count,4);
        if(memcmp(id,"KBO829N1",8) || count>32)return {};
        for(U i=0;i<count;++i){
            U h[7];NamePatch p{};
            read(h,sizeof h);read(&p.tag,8);
            if(h[0]>64 || h[1]>64 || h[2]>2000 || h[3]>200 || h[4]>250 || h[5]>32 || h[6]>2000)return {};
            p.count=h[2];p.literals=h[3];p.stack=h[4];
            p.source.resize(h[0]);p.name.resize(h[1]);
            read(p.source.data(),h[0]);read(p.name.data(),h[1]);
            for(U j=0;j<h[5];++j){
                U n;read(&n,4);
                if(n>200)return {};
                std::string s(n,' ');read(s.data(),n);
                p.strings.push_back(std::move(s));
            }
            for(U j=0;j<h[6];++j){
                NameStep s{};unsigned char copy;
                read(&s.value,4);read(&s.code,4);read(&copy,1);
                s.copy=copy!=0;
                if(s.copy && (s.value<0 || U(s.value)>p.count || s.code>p.count-U(s.value)))return {};
                p.steps.push_back(s);
            }
            out.push_back(std::move(p));
        }
        if(file.peek()!=std::char_traits<char>::eof())return {};
    }catch(...){return {};}
    return out;
}

class NameEntry {
    static constexpr U heap=0x8c100000,span=0x390000,room=0x10000;
    static constexpr U functionType=0x08002000,stringType=0x08000010,functionTable=0x81193950;
    std::vector<NamePatch> patches=name_patches();
    U arena=0;
    Bytes data;
    U word(U address)const{U v=0;memcpy(&v,data.data()+address-heap,4);return v;}
    bool inside(U address,U n)const{return address>=heap && address<heap+span && n<=heap+span-address && !(address&3);}
    std::string text(U address)const{
        if(!inside(address,28) || !inside(address,28+std::min(word(address+20),span/2)))return {};
        return std::string((const char*)data.data()+address-heap+28,word(address+20));
    }
    // Common words such as "open" are created by the executable and live
    // outside the script heap.
    std::string name(KboGuest& g,U address)const{
        if(inside(address,28))return text(address);
        U head[7];
        if(address<0x80000000 || address>=0xa0000000 || (address&3) || !g.read(g.mem,head,address,sizeof head) || head[5]>200)return {};
        std::string s(head[5],' ');
        return s.empty() || g.read(g.mem,s.data(),address+28,U(s.size()))?s:std::string();
    }
    // Lay out one function: header, instructions, literals and new strings.
    bool build(KboGuest& g,NamePatch& p,U original,U closure,U to,U limit,U& used){
        const U literals=word(original+56);
        if(!inside(literals,p.literals*8) || !inside(original,96+p.count*8))return false;
        U sample=0;
        for(U i=0;i<p.literals && !sample;++i)
            if(word(literals+8*i)==stringType && inside(word(literals+8*i+4),28))sample=word(literals+8*i+4);
        if(!sample || word(closure+20)!=word(sample+12))return false;
        Bytes code;
        auto put=[](Bytes& b,U v){for(U i=0;i<4;++i)b.push_back((v>>(8*i))&255);};
        const auto* instructions=data.data()+original-heap+96;
        for(auto s:p.steps){
            if(s.copy)code.insert(code.end(),instructions+8*U(s.value),instructions+8*(U(s.value)+s.code));
            else{put(code,U(s.value));put(code,s.code);}
        }
        Bytes out(data.begin()+original-heap,data.begin()+original-heap+96);
        out.insert(out.end(),code.begin(),code.end());
        const U table=to+U(out.size());
        U next=table+8*(p.literals+U(p.strings.size()));
        out.insert(out.end(),data.begin()+literals-heap,data.begin()+literals-heap+8*p.literals);
        Bytes pool;
        for(const auto& s:p.strings){
            put(out,stringType);put(out,next+U(pool.size()));
            for(U v:{word(sample),0x10000000u,0u,word(sample+12),0u,U(s.size()),0u})put(pool,v);
            pool.insert(pool.end(),s.begin(),s.end());
            pool.push_back(0);
            while(pool.size()&3)pool.push_back(0);
        }
        out.insert(out.end(),pool.begin(),pool.end());
        auto set=[&](U offset,U v){memcpy(out.data()+offset,&v,4);};
        set(4,0x10000000);                      // never released by the VM
        set(28,std::max(p.stack,word(original+28)));
        set(52,p.literals+U(p.strings.size()));
        set(56,table);
        set(92,U(code.size()/8));
        used=(U(out.size())+15)&~15u;
        if(used>limit || !g.write(g.mem,to,out.data(),U(out.size())))return false;
        // Confirm the new function is complete before its address is published.
        Bytes check(out.size());
        U now[2];
        return g.read(g.mem,check.data(),to,U(check.size())) && check==out &&
            g.read(g.mem,now,closure+32,8) && now[0]==functionType && now[1]==original;
    }
public:
    void tick(KboGuest& g){
        if(patches.empty() || g.frame<60 || g.frame%20)return;
        bool pending=false;
        for(auto& p:patches){
            U now=0;
            if(p.closure && (!g.read(g.mem,&now,p.closure+36,4) || now!=p.built))p.closure=0;
            pending|=!p.closure;
        }
        if(!pending)return;
        data.resize(span);
        if(!g.read(g.mem,data.data(),heap,span))return;
        if(!arena)arena=g.reserve(g.mem,room);
        if(!arena)return;
        std::map<U,U> closures;
        for(U a=heap+36;a<heap+span;a+=4)
            if(word(a-4)==functionType && inside(word(a),96) && word(a-36)!=0 && word(a-12)==0x01000001)
                closures[word(a)]=a-36;
        // The functions share a longer name format. Install all or none, since
        // the original dialog fails when it is given more than four letters.
        struct Found { U index,closure,to,used; };
        std::vector<Found> ready;
        bool complete=true;
        for(U i=0;i<patches.size() && complete;++i){
            auto& p=patches[i];
            if(p.closure)continue;
            U found=0,owner=0,matches=0;
            for(auto [function,closure]:closures){
                if(word(function)!=functionTable || word(function+92)!=p.count || word(function+52)!=p.literals ||
                   !inside(function,96+p.count*8) || name(g,word(function+24))!=p.name ||
                   !name(g,word(function+16)).ends_with("/"+p.source))continue;
                Bytes code(data.begin()+function-heap+96,data.begin()+function-heap+96+8*p.count);
                if(fingerprint(code)!=p.tag)continue;
                found=function;owner=closure;++matches;
            }
            // The dialog needs more than an equal share. It is stored first.
            const U to=i?arena+0x3000+(i-1)*0x1400:arena;
            const U limit=i?0x1400:0x3000;
            U used=0;
            complete=matches==1 && to+limit<=arena+room && build(g,p,found,owner,to,limit,used);
            if(complete)ready.push_back({i,owner,to,used});
        }
        if(complete)for(auto f:ready){
            auto& p=patches[f.index];
            const bool ok=g.write(g.mem,f.closure+36,&f.to,4);
            if(ok){p.closure=f.closure;p.built=f.to;}
            if(auto log=fopen("kbo-local.log","a")){
                fprintf(log,"Name function %s %s frame %llu at %08x size %u\n",p.name.c_str(),ok?"ready":"skipped",g.frame,f.to,f.used);
                fclose(log);
            }
        }
        Bytes().swap(data);
    }
};
}
