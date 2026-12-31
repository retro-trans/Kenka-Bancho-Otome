// Preserve local source before optionally following a private translation queue.
#define KBO_LANGUAGE
#include "english.hpp"
#include <cstring>
#include <cstdio>
#include <vector>
#include <set>
#include <map>
#include <filesystem>
#include <fstream>
#include <chrono>
namespace {
struct View {uint32_t base, data, offsets, text, end;};
}
#include "source_queue.hpp"
namespace {
constexpr uint32_t block=0x80000;
std::map<uint32_t,std::string> sizes;
}
#include "panel_source.hpp"
#include "ui_literals.hpp"
#include "ui_source.hpp"
namespace {
std::set<std::pair<uint32_t,uint32_t>> seen;
void visit(KboGuest &g,uint32_t addr){
    static std::vector<unsigned char> buf(block+64);
    uint32_t end=addr>=0x8e100000?0x8f530000:addr<0x8cf00000?0x8cf00000:0x8d7c0000;
    auto limit=std::min(uint32_t(buf.size()),end-addr);
    if(!g.read(g.mem,buf.data(),addr,limit))return;
    resources(g,addr,buf.data(),limit);
    for(uint32_t i=0;i<block && i+sizeof(View)<=limit;i+=4){
        if(buf[i+3]<0x81 || buf[i+3]>=0x90 || buf[i]!=buf[i+4])continue;
        View v; memcpy(&v,buf.data()+i,sizeof v);
        if(v.base!=v.data || v.data<0x81800000 || v.data>=0x90000000 ||
           v.offsets<=v.data || v.text<=v.offsets || v.end<=v.text ||
           v.end-v.data>3000000)continue;
        uint32_t bytes=v.end-v.data;
        auto it=sizes.find(bytes+46);
        if(it==sizes.end())continue;
        const bool already=seen.count({v.base,bytes})!=0;
        if(already && (bytes>10000 || queueAt>=queueNames.size()))continue;
        std::vector<unsigned char> content(bytes);
        if(!g.read(g.mem,content.data(),v.data,bytes))continue;
        auto pos=v.offsets-v.data;
        if(content[pos]<13 || content[pos]>16 || content[bytes-1])continue;
        if(already){
            try{
                if(SourceTable(content,pos,v.text-v.data).name()!=queueNames[queueAt])continue;
            }catch(...){continue;}
        }
        seen.insert({v.base,bytes});
        // Work from the immutable in-memory snapshot. Never hold up the
        // source link while waiting for a large local file to finish writing.
        source_step(g,v,content);
        char file[160];
        std::string id=it->second;
        try{
            SourceTable tab(content,pos,v.text-v.data);
            auto n=tab.name();
            if(n.ends_with(".ks") && n.size()<36 &&
               n.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.")==std::string::npos)
                id=n;
        }catch(...){}
        snprintf(file,sizeof file,"../../source/loaded/%s_%u_%u_%u_%u.bin",id.c_str(),pos,v.text-v.offsets,bytes-pos,it->first);
        if(!std::filesystem::exists(file))
            std::ofstream(file,std::ios::binary).write((char*)content.data(),content.size());
        if(auto f=fopen("../../source/loaded/index.log","a")){
            fprintf(f,"%llu %08x %08x %s\n",g.frame,addr+i,v.data,file);fclose(f);
        }
    }
}
}
void kbo_english(KboGuest *g){
    static const bool source=std::filesystem::current_path().filename()=="source-jp";
    if(!source)return;
    if((sheetSource=="@last" || sheetSource=="@meter") && queueAt==2)
        small_sheets(*g);
    if(panelsOnly)ui_literals(*g);
    if(panelsOnly && !pendingPanels.empty())finish_panels(*g);
    if(missionSource && queueAt>=2){
        for(auto a:{0x8d280000u,0x8d300000u,0x8e380000u,0x8e400000u,0x8e780000u,0x8e800000u})
            visit(*g,a);
    }
    if(g->frame>=2 && (g->frame<549 || panelsOnly || (tutorialSource && queueAt>=2)))config_text(*g);
    if(g->frame==1){
        std::ifstream list("../../source/loaded/sizes.txt");
        uint32_t size;std::string name;
        while(list>>size>>name)sizes[size]=name;
        init_source();
    }
    for(auto a:{0x8d100000u,0x8d700000u,0x8d180000u,0x8d780000u}) visit(*g,a);
    for(unsigned a=0x8cb00000;a<0x8cc10000;a+=block)visit(*g,a);
    if((instructionSource || missionSource || !sheetSource.empty()) && g->frame>=2040 && queueAt<queueNames.size()){
        for(unsigned a=0x8cc80000;a<0x8cf00000;a+=block)visit(*g,a);
        for(unsigned a=0x8d200000;a<0x8d700000;a+=block)visit(*g,a);
    }
    visit(*g,0x8cf00000u+block*(g->frame%16));
}
