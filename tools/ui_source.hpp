// PCSG00829 Japanese reader. Save only text from plain PSB string tables.
// Used by the disposable source-jp profile. No English patch or gameplay here.
namespace {
const bool panelsOnly=std::filesystem::current_path().filename()=="source-jp" &&
    std::filesystem::exists("../../source/loaded/panels.request");
void resources(KboGuest&g,uint32_t addr,const unsigned char* buf,uint32_t bytes){
    static std::set<std::pair<uint32_t,uint32_t>> done;
    if(bytes<44)return;
    for(uint32_t i=0;i+44<=bytes;i++){
        const auto next=(const unsigned char*)memchr(buf+i,'P',bytes-43-i);
        if(!next)return;
        i=uint32_t(next-buf);
        if(memcmp(buf+i,"PSB\0",4)!=0)continue;
        uint32_t fields[10];memcpy(fields,buf+i,sizeof(fields));
        const auto root=fields[9],keys=fields[3],off=fields[4],text=fields[5],end=fields[6];
        const auto base=addr+i;
        // The nine taunt sheets can occupy the same buffer with identical
        // headers. Record each distinct layer table before deduplicating.
        if(!sheetSource.empty() && queueAt>=2 && keys==44 && root>44 && root<off &&
           off>8000 && off<20000 && off<text && text<end && end<30000){
            static std::set<Bytes> captured;
            Bytes layer(end-keys);
            if(g.read(g.mem,layer.data(),base+keys,end-keys) &&
               layer[0]>=13 && layer[0]<=16 && layer[root-keys]==33 && !layer.back() &&
               captured.insert(layer).second){
                char name[160];
                snprintf(name,sizeof name,"../../source/loaded/motion%llu-%zu_%u_%u_%u_%u.bin",
                         g.frame,captured.size(),off-keys,text-off,end-off,fields[8]);
                std::ofstream(name,std::ios::binary).write((char*)layer.data(),layer.size());
            }
            if(sheetSource!="@remaining" && sheetSource!="@reference" && (off==13795 || off==9046 || off==10920))continue;
        }
        if(done.contains({base,end}) && !(off==570 && fields[8]==640 && queueAt>=2))continue;
        static std::set<std::pair<uint32_t,uint32_t>> headers;
        if(keys>=40&&keys<=48&&headers.emplace(base,end).second){
            if(auto f=fopen("../../source/loaded/ui-headers.log","a")){
                fprintf(f,"%llu %08x %u %u %u %u %u %u %u %u\n",g.frame,base,keys,root,off,text,end,fields[7],fields[8],end+6);fclose(f);
            }
        }
        if(keys<40||keys>=root||root>=off||off>=text||text>=end||end>3000000)continue;
        if(end+6==1397||end+6==5386||end+6==23872||end+6==2734){
            std::vector<unsigned char> index(end-keys);
            if(g.read(g.mem,index.data(),base+keys,end-keys) && index[0]>=13 && index[0]<=16 &&
               memcmp(index.data()+end-keys-8,"archive",8)==0){
                char name[128];
                snprintf(name,sizeof name,"../../source/loaded/catalog_%u_%u_%u_%u.bin",
                    off-keys,text-off,end-off,end+6);
                if(!std::filesystem::exists(name))std::ofstream(name,std::ios::binary).write((char*)index.data(),index.size());
            }
        }
        std::vector<unsigned char> s(end-off);
        if(!g.read(g.mem,s.data(),base+off,end-off) || s.back()!=0)continue;
        uint32_t width=s[0]-12;
        if(width<1||width>4||s.size()<width+2)continue;
        uint32_t count=0;
        memcpy(&count,s.data()+1,width);
        uint32_t stride=s[1+width]-12;
        if(!count||count>100000||stride<1||stride>4||width+2+stride*count!=text-off)continue;
        if(panelsOnly || ((instructionSource || missionSource) && off==570 && fields[8]==640))
            panel_source(g,base,fields);
        done.emplace(base,end);
        if(auto f=fopen("../../source/loaded/ui-index.log","a")){
            fprintf(f,"%llu %08x %u %u %u %u\n",g.frame,base,off,text,end,count);fclose(f);
        }
        auto object=sizes.find(end+6);
        // Save glyph metrics and UI layer names, excluding image chunks.
        bool metrics=(keys==40 && root==38572 && count==4);
        if(metrics || (keys==44 && fields[7]>end+3 && fields[8]>fields[7])){
            std::vector<unsigned char> data(end-keys);
            if(g.read(g.mem,data.data(),base+keys,end-keys) &&
                data[0]>=13 && data[0]<=16 && data[root-keys]==33){
                char file[128];
                snprintf(file,sizeof file,"../../source/loaded/%s_%u_%u_%u_%u.bin",
                    metrics?"metrics":"layers",off-keys,text-off,end-off,fields[8]);
                if(!std::filesystem::exists(file))std::ofstream(file,std::ios::binary).write((char*)data.data(),data.size());
            }
        }
        if(object!=sizes.end() && object->second.starts_with("config")){
            std::vector<unsigned char> scene(end-keys);
            if(g.read(g.mem,scene.data(),base+keys,end-keys)){
                char name[128];
                snprintf(name,sizeof name,"../../source/loaded/%s_%u_%u_%u_%u.bin",
                    object->second.c_str(),off-keys,text-off,end-off,end+6);
                if(!std::filesystem::exists(name))std::ofstream(name,std::ios::binary).write((char*)scene.data(),scene.size());
            }
        }
        // Save candidates for interface translation only. Ignore scenario
        // dialogue, binary media, and objects without Japanese string data.
        const auto first=s.begin()+text-off;
        if(std::count(first,s.end(),0xe3)==0 || std::count(first,s.end(),0)!=count)continue;
        static constexpr char script[]="*dummy1";
        if(std::search(first,s.end(),script,script+7)!=s.end())continue;
        char file[128];
        snprintf(file,sizeof file,"../../source/loaded/ui_%u_%u_%u.tbl",off,text,end);
        if(!std::filesystem::exists(file))std::ofstream(file,std::ios::binary).write((char*)s.data(),s.size());
    }
}
void config_text(KboGuest&g){
    static std::vector<unsigned char> buf(0x40000);
    auto inspect=[&](uint32_t at,uint32_t size=0x40000){
        if(g.read(g.mem,buf.data(),at,size)){
            resources(g,at,buf.data(),size);
        }
    };
    if(panelsOnly){
        if(g.frame<240 || (g.frame>520 && g.frame<1120))return;
        if(g.frame>=1440 && g.frame<=1530){
            for(uint32_t at=0x8cb00000;at<0x8d140000;at+=0x40000)inspect(at);
            for(uint32_t at=0x8d140000;at<0x8e100000;at+=0x40000)inspect(at);
            for(uint32_t at=0x8e980000;at<0x8f500000;at+=0x40000)inspect(at);
        }
        for(uint32_t at=0x8e100000;at<0x8e980000;at+=0x40000)inspect(at);
        if(!sheetSource.empty() && queueAt>=2){
            for(uint32_t at=0x8cc00000;at<0x8d7c0000;at+=0x40000)inspect(at);
            if(sheetSource=="@remaining" || sheetSource=="@reference" || sheetSource=="@last"){
                for(uint32_t at=0x8d7c0000;at<0x8e100000;at+=0x40000)inspect(at);
                for(uint32_t at=0x8c080000;at<0x8c100000;at+=0x40000)inspect(at);
            }
            return;
        }
        for(uint32_t at=0x8d140000;at<0x8d5c0000;at+=0x40000)
            if((at>>18)%2==g.frame%2)inspect(at);
        for(uint32_t at=0x89870000;at<0x898f0000;at+=0x10000)inspect(at,0x10000);
        return;
    }
    for(uint32_t at=0x8c080000;at<0x8c100000;at+=0x40000)inspect(at);
    for(uint32_t at=0x89800000;at<0x89a00000;at+=0x10000)inspect(at,0x10000);
    for(uint32_t at=0x8c440000;at<0x8c500000;at+=0x10000)inspect(at,0x10000);
    if(tutorialSource && queueAt>=2){
        for(uint32_t at=0x8cc00000;at<0x8d7c0000;at+=0x40000)
            if((at>>18)%4==g.frame%4)inspect(at);
        for(uint32_t at=0x8e100000;at<0x8f540000;at+=0x40000)
            if((at>>18)%8==g.frame%8)inspect(at);
    }
    for(uint32_t at=0x81000000;at<0x8f540000;at+=0x10000)
        if((at>>16)%128==g.frame%128)inspect(at,0x10000);
}
}
