// Read complete, unmodified menu sheets from the Japanese PSB loading buffer.
// The source profile is the only caller. No audio, scenes or player profiles.
namespace {
struct PanelBuffer {
    U base;
    U pixel;
    U size;
    U fields[10];
    uint64_t until;
    std::string name;
};
std::vector<PanelBuffer> pendingPanels;
// In the source viewer, short-lived small images may not be resident for
// an entire vblank. Read just the known Japanese UI staging buffer.
void small_sheets(KboGuest& g){
    using Clock=std::chrono::steady_clock;
    static const std::map<U,U> want{{570,558720},{15316,2145472},{38394,1928896},
        {8959,118144},{6447,58848},{29113,1377664}};
    constexpr U bases[]={0x8d2c16c0,0x8d539800,0x8d4f5410,0x8d30ceb0,
        0x8d305ab0,0x8d584ff0,0x8d2eacc0,0x8d2fc0a0,0x8d34e920,0x8d3148e0,0x8d5479f0,
        0x8d503600,0x8d30c9e0,0x8d2e9890,0x8d4aae20,0x8d5931d0,
        0x8e3c3c00,0x8e37f810,0x8e7e7410,0x8e4083f0,0x8d10bc30,0x8d110c30,
        0x8d111380,0x8d16d800,0x8d49ebd0,0x8d7935e0,0x8d30c930,0x8d156f80};
    static Bytes tmp(2145472);
    U head[10];
    auto until=Clock::now()+std::chrono::milliseconds(12);
    while(Clock::now()<until)for(auto addr:bases){
        if(!g.read(g.mem,head,addr,sizeof head))continue;
        if(memcmp(head,"PSB\0",4))continue;
        auto spec=want.find(head[4]);
        if(spec==want.end() || (head[3]!=44 && head[3]!=40) || head[8]>=spec->second ||
           head[8]<=head[6] || head[9]>=head[4] || head[5]<=head[4] || head[6]<=head[5])continue;
        const U n=spec->second;
        if(!g.read(g.mem,tmp.data(),addr,n) || memcmp(tmp.data(),head,sizeof head) ||
           tmp[head[9]]!=33 || tmp[head[6]-1]!=0)continue;
        if(head[4]==570 && memcmp(tmp.data()+593,"ev_mission_7",12))continue;
        // Embedded PSBs indicate stale contents beyond a metadata object.
        bool stale=false;
        for(U p=head[8];p+44<n;p+=4)
            if(tmp[p]=='P' && !memcmp(tmp.data()+p,"PSB\0",4) &&
                (tmp[p+12]==40 || tmp[p+12]==44)){stale=true;break;}
        if(stale)continue;
        char file[128];
        snprintf(file,sizeof file,"../../source/loaded/small%llu_%u_%u_%u.psb",
                 g.frame,head[4],head[8],n-head[8]);
        std::ofstream(file,std::ios::binary).write((char*)tmp.data(),n);
    }
}
void finish_panels(KboGuest& g) {
    for(auto it=pendingPanels.begin();it!=pendingPanels.end();){
        const auto &p=*it;
        U head[10];
        if(g.frame>p.until || !g.read(g.mem,head,p.base,sizeof head) ||
           memcmp(head,p.fields,sizeof head)){
            it=pendingPanels.erase(it);
            continue;
        }
        // The header becomes visible before the final UI sheet is ready.
        // Accept later copies only while this same object owns the buffer.
        Bytes data(p.size);
        if(g.read(g.mem,data.data(),p.base,p.size) &&
           !memcmp(data.data(),p.fields,sizeof head) &&
           g.read(g.mem,head,p.base,sizeof head) && !memcmp(head,p.fields,sizeof head)){
            bool next=false;
            for(U i=p.pixel;i+44<=p.size;i+=4)
                if(data[i]=='P' && !memcmp(&data[i],"PSB\0",4) &&
                    (data[i+12]==40 || data[i+12]==44)){next=true;break;}
            if(!next)std::ofstream(p.name,std::ios::binary).write((char*)data.data(),p.size);
        }
        ++it;
    }
}
void panel_source(KboGuest&g,uint32_t base,const uint32_t *fields){
    static const std::set<U> panels{
       58848,2739808,5632128,3051584,8403264,2145472,1700800,193088,
       118144,1928896,416832,1053504,3884096,8191936,3034976,2769728,
       2506048,2506080,2771168,3030912,2506368,2840672,2359328,1607520,
       1060288,4516832,5577568,3673152,390976,1288768,1377664,11032768,3704896,
       11915168,10517024,4480448,4311008,61888,558720
    };
    U end=fields[6],lens=fields[7],pixel=fields[8];
    bool lesson=fields[3]==40 && fields[4]==570 && pixel==640;
    if((fields[3]!=44 && !lesson) || lens<=end+3 || pixel<=lens || pixel>end+10000 || pixel%32)return;
    Bytes info(pixel-end);
    if(!g.read(g.mem,info.data(),base+end,U(info.size())))return;
    auto array=[&](U at,U cap,std::vector<U>&values){
        if(at+3>cap || cap>info.size())return false;
        U width=info[at++]-12,count=0;
        if(width<1||width>4||at+width>=cap)return false;
        memcpy(&count,info.data()+at,width);at+=width;
        U stride=info[at++]-12;
        if(stride<1||stride>4||!count||count>1024||at+count*stride>cap)return false;
        values.resize(count);
        for(auto &n:values){memcpy(&n,info.data()+at,stride);at+=stride;}
        return true;
    };
    std::vector<U> offsets,lengths;
    if(!array(0,lens-end,offsets)||!array(lens-end,pixel-end,lengths)||offsets.size()!=lengths.size())return;
    U bytes=0;
    for(U i=0;i<offsets.size();++i){
        if(offsets[i]>12000000 || !lengths[i] || lengths[i]>12000000)return;
        bytes=std::max(bytes,offsets[i]+lengths[i]);
    }
    if(!panels.contains(pixel+bytes))return;
    char filename[128];
    snprintf(filename,sizeof filename,"../../source/loaded/panel_%u_%u_%u.psb",fields[4],pixel,bytes);
    if(lesson || ((sheetSource=="@remaining" || sheetSource=="@reference" || sheetSource=="@last") && queueAt>=2)){
        Bytes data(end-fields[3]);
        if(!g.read(g.mem,data.data(),base+fields[3],U(data.size())))return;
        uint64_t tag=14695981039346656037ULL;
        for(auto c:data)tag=(tag^c)*1099511628211ULL;
        snprintf(filename,sizeof filename,"../../source/loaded/sheet%016llx_%u_%u_%u.psb",tag,fields[4],pixel,bytes);
    }
    if(std::filesystem::exists(filename))return;
    if(base>=0x8e100000){
        PanelBuffer waiting{base,pixel,pixel+bytes,{},g.frame+5,filename};
        memcpy(waiting.fields,fields,sizeof waiting.fields);
        pendingPanels.push_back(waiting);
    }
    Bytes data(pixel+bytes);
    if(!g.read(g.mem,data.data(),base,U(data.size())) || memcmp(data.data(),fields,40) ||
        data[fields[3]]<13||data[fields[3]]>16 || data[fields[9]]!=33)return;
    if(memcmp(data.data()+end,info.data(),info.size()))return;
    // The engine also keeps a metadata-only object right next to unrelated
    // resources. Its header is identical, but it has no contiguous textures.
    for(U p=pixel;p+44<=data.size();p+=4){
        if(data[p]!='P'||memcmp(data.data()+p,"PSB\0",4))continue;
        if(data[p+12]==40||data[p+12]==44)return;
    }
    if(auto f=fopen("../../source/loaded/panel.log","a")){
        fprintf(f,"%llu %08x %u %u %u %u\n",g.frame,base,fields[4],pixel,bytes,U(offsets.size()));
        fclose(f);
    }
    std::ofstream(filename,std::ios::binary).write((char*)data.data(),data.size());
}
}
