// For a discarded source cache only. Redirect the script's opening link to
// the next filename in the translator's index. Never write files in the app.
#include <string>
#include <stdexcept>
#include <algorithm>
#include <cctype>
#include <sstream>
namespace {
using U=uint32_t;
using Bytes=std::vector<unsigned char>;
struct SourceTable {
    const Bytes &d;
    U root,off,text;
    std::vector<U> x,y,z,strings;
    static void need(bool b){if(!b)throw std::runtime_error("layout");}
    U read(U pos,U n){
        need(n>=1 && n<=4 && pos<=d.size()-n);
        U value=0;memcpy(&value,&d[pos],n);return value;
    }
    std::vector<U> list(U &p){
        U w=d.at(p++)-12,n=read(p,w);p+=w;
        w=d.at(p++)-12;need(w>=1 && w<=4 && n<=d.size()/w);
        std::vector<U> items(n);
        for(auto &v:items){v=read(p,w);p+=w;}
        return items;
    }
    SourceTable(const Bytes &b,U a,U t):d(b),root(0),off(a),text(t){
        x=list(root);y=list(root);z=list(root);
        auto p=a;strings=list(p);need(p==t);
    }
    std::string key(U id){
        std::string k;
        for(U a=y.at(z.at(id));a;a=y.at(a)){
            need(k.size()<255);
            k+=char(a-x.at(y.at(a)));
        }
        std::reverse(k.begin(),k.end());return k;
    }
    U field(U p,const char* k){
        need(d.at(p++)==33);auto ids=list(p),ofs=list(p);
        for(U i=0;i<ids.size();++i)if(key(ids[i])==k)return p+ofs.at(i);
        return 0;
    }
    U first(U p){
        need(p && d.at(p++)==32);auto ofs=list(p);return p+ofs.at(0);
    }
    U index(U p){need(p && d.at(p)>=21 && d.at(p)<=24);return read(p+1,d.at(p)-20);}
    std::string value(U i){
        U at=text+strings.at(i); need(at<d.size() && !d.back());
        return (const char*)&d[at];
    }
    std::string name(){return value(index(field(root,"name")));}
    bool menu_sheets(KboGuest &g,U base,const std::string& group){
        need(name()=="1_04_04_08.ks");
        // Reuse the eight-page instruction viewer to read the menu labels
        // from motion resources. No commands to enter a fight or save.
        const std::vector<std::string> choices = group=="@meter" ?
            std::vector<std::string>{"gauge","date_cutin","gauge","kenka_action_serifu",
                "gauge","tanka_input","gauge","date_cutin"} :
            group=="@last" ?
            std::vector<std::string>{"menchi_select_ki","date_cutin","tanka_serifu_otoko","gauge",
                "date_cutin","tanka_input","gauge","date_cutin"} :
            group=="@reference" ?
            std::vector<std::string>{"menchi_select_rei","ev_kbo_a-1","ev_kbo_b-1","ev_kbo_b-2-1",
                "ev_mission_4","ev_mission_7","date_cutin","autoskip"} :
            group=="@remaining" ?
            std::vector<std::string>{"menchi_select_ki","menchi_select_rei","tanka_serifu_tyou",
                "autoskip","date_cutin","gauge","kenka_action_serifu","tanka_input"} :
            group=="@cards" ?
            std::vector<std::string>{"tanka_serifu_ki","tanka_serifu_kaku","tanka_serifu_rei","tanka_serifu_waza",
                "tanka_serifu_ikari","tanka_serifu_koi","tanka_serifu_tyou","tanka_serifu_wara"} :
            group=="@prompts" ?
            std::vector<std::string>{"menchi_select_ki","menchi_select_rei","name","saveload",
                "cgmode","kenka_action_serifu","tanka_input","autoskip"} :
            group=="@expressions" ?
            std::vector<std::string>{"menchi_select_ki","menchi_select_kaku","menchi_select_rei",
                "menchi_select_ikari","menchi_select_koi","menchi_select_tyou","date","date_cutin"} :
            std::vector<std::string>{"kenka_action_serifu","kenka_action","battle_result_win_normal",
                "battle_result_lose_normal","gauge","autoskip","select","manual"};
        auto a=field(root,"scenes")+1;
        auto scenes=list(a);
        U link=field(first(field(a+scenes[0],"nexts")),"target");
        U free=0,len=d[off]-12,stride=d[off+1+len]-12;
        need(stride==2 && value(index(link))=="*dummy1");
        for(U i=0;i<8;++i){
            auto scene=a+scenes.at(2+i*2),id=index(field(scene,"label"));
            need(value(id)=="*dummy"+std::to_string(2+i) && id<256);
            auto slot=296+i;
            need(value(slot).starts_with("ev_kbo_b-"));
            auto filename=choices[i]+(choices[i].starts_with("ev_")?"":".mtn");
            while(free<strings.size() && (!value(free).starts_with("「") ||
                  value(free).size()<filename.size()))++free;
            need(free<strings.size());
            auto pos=strings.at(free++);
            if(!g.write(g.mem,base+text+pos,filename.c_str(),U(filename.size()+1)))return false;
            if(!g.write(g.mem,base+off+2+len+slot*stride,&pos,stride))return false;
            if(!g.write(g.mem,base+link+1,&id,d[link]-20))return false;
            link=field(first(field(scene,"nexts")),"target");
            need(value(index(link)).starts_with("*commandreturn"));
        }
        return true;
    }
    bool later_missions(KboGuest &g,U base){
        // Four b-2 page names and the mission names have identical byte
        // lengths. Ask this one original image sequence for the four cards.
        need(name()=="1_04_04_08.ks");
        auto target=field(first(field(first(field(root,"scenes")),"nexts")),"target");
        need(value(index(target))=="*dummy1");
        U id=0,found=0;
        for(U i=0;i<strings.size();i++){
            auto key=value(i);
            if(key=="*dummy3")id=i;
            if(key.size()!=12||!key.starts_with("ev_kbo_b-2-")||key.back()<'1'||key.back()>'4')continue;
            std::string path="ev_mission_";
            path+=char(key.back()+3);
            need(path.size()==key.size());
            if(!g.write(g.mem,base+text+strings.at(i),path.c_str(),U(path.size())))return false;
            ++found;
        }
        need(found==4 && id>0 && id<256);
        return g.write(g.mem,base+target+1,&id,d[target]-20);
    }
    bool tutorial_source(KboGuest&g,U base,bool selector){
        need(name()=="1_04_04_08.ks");
        auto start=first(field(root,"scenes"));
        need(value(index(field(start,"label")))=="*start");
        auto dest=first(field(start,"nexts"));
        auto target=field(dest,"target");
        need(value(index(target))=="*dummy1" && value(index(field(dest,"storage")))==name());
        // Get the first Japanese set of phrase cards without waiting at the
        // preceding selector. Only the exact original tutorial can use this.
        auto p=field(root,"scenes");
        need(d.at(p++)==32);auto indices=list(p);
        U intro=0,cards=0;
        for(auto relative:indices){
            auto scene=p+relative;
            auto id=index(field(scene,"label"));
            if(value(id)=="*tutorial01")intro=scene;
            if(value(id)=="*dummy14")cards=id;
        }
        need(intro && cards && cards<256);
        auto link=field(first(field(intro,"nexts")),"target");
        auto expr=index(first(field(intro,"postevals")));
        need(value(index(link))=="*dummy11" && value(expr)=="CacheSet(false)");
        constexpr char firstSet[]="menchiSelect(0)";
        need(value(expr).size()==sizeof(firstSet)-1);
        if(!selector){
            if(!g.write(g.mem,base+text+strings.at(expr),firstSet,sizeof(firstSet)))return false;
            if(!g.write(g.mem,base+link+1,&cards,d[link]-20))return false;
        }
        for(U i=0;i<strings.size();++i)if(value(i)=="*tutorial01"){
            need(i<256);
            return g.write(g.mem,base+target+1,&i,d[target]-20);
        }
        return false;
    }
    // The seven scripts share 17 illustrated instructions. Follow only the
    // original image commands, leaving the final page on its input prompt.
    bool signs(KboGuest &g,U base,const std::string &following){
        auto p=field(root,"scenes");
        need(d.at(p++)==32);auto indices=list(p);
        auto start=p+indices.at(0);
        U prev=first(field(start,"nexts")),count=0;
        need(value(index(field(start,"label")))=="*start");
        for(auto relative:indices){
            auto scene=p+relative,id=index(field(scene,"label"));
            if(!value(id).starts_with("*dummy"))continue;
            auto links=field(scene,"nexts");
            if(!links)continue;
            auto a=links+1;
            if(list(a).empty())continue;
            auto dest=first(links),t=field(dest,"target");
            if(!t||!value(index(t)).starts_with("*commandreturn"))continue;
            auto link=field(prev,"target");
            need(id<256 && value(index(field(dest,"storage")))==name());
            if(!g.write(g.mem,base+link+1,&id,d[link]-20))return false;
            auto after=std::find(indices.begin(),indices.end(),relative)+1;
            need(after!=indices.end());
            auto waitScene=p+*after;
            need(index(field(waitScene,"label"))==index(t));
            auto cursor=field(waitScene,"nexts")+1;
            auto entries=list(cursor);
            need(entries.size()==2);
            prev=cursor+entries[1];++count;
        }
        need(count>0 && count<=8);
        if(!following.empty())return next(g,base,following,prev);
        auto last=field(prev,"target");
        auto repeat=index(field(first(field(p+indices.at(3),"nexts")),"target"));
        need(value(repeat)=="*commandreturn01");
        return g.write(g.mem,base+last+1,&repeat,d[last]-20);
    }
    bool next(KboGuest&g,U base,const std::string& target,U from=0){
        U start=first(field(root,"scenes"));
        U label=index(field(start,"label"));need(value(label)=="*start");
        U dest=from?from:first(field(start,"nexts"));
        U st=field(dest,"storage"),t=field(dest,"target");
        auto file=value(index(st));
        need((file==name() && t && value(index(t)).starts_with("*") && index(t)!=label)
             || (!t && file=="sinario_return.ks"));
        need(label < (1u<<(8*(d[t]-20))));
        // Map-only files have no dialogue. Their inactive selection macros
        // are unused too, since collection leaves directly from *start.
        U freeSlot=0;
        for(U i=1;i<strings.size();i++){
            const auto s=value(i);
            if(s.size()>=target.size() && (s.starts_with("「") || s.starts_with("（") ||
                 s.starts_with("[seladd "))){freeSlot=i;break;}
        }
        if(!freeSlot)for(U i=1;i<strings.size();i++){
            const auto s=value(i);
            if(s.size()>=target.size() && s.starts_with("*") && s!="*start" && i!=index(t)){freeSlot=i;break;}
        }
        need(freeSlot!=0);
        U replacementIndex=freeSlot;
        if(freeSlot>255 && d[st]==21){
            // The unused local branch is now a reference to the next filename.
            need(t);replacementIndex=index(t);need(replacementIndex<=255);
            U lengthBytes=d[off]-12, stride=d[off+1+lengthBytes]-12;
            U entry=base+off+2+lengthBytes+stride*replacementIndex;
            need(stride<=4 && strings[freeSlot]+target.size()<d.size()-text);
            if(!g.write(g.mem,entry,&strings[freeSlot],stride))return false;
        }
        U address=base+text+strings[freeSlot];
        if(!g.write(g.mem,address,target.c_str(),U(target.size()+1)))return false;
        if(!g.write(g.mem,base+st+1,&replacementIndex,d[st]-20))return false;
        if(t && !g.write(g.mem,base+t+1,&label,d[t]-20))return false;
        // Short conversations begin in the entry block itself. Use an empty
        // source preview in that case, leaving the saved text intact on disk.
        if(field(start,"texts")){
            unsigned char empty[]={32,13,0,13},zero=4;
            for(auto key:{"preevals","postevals","texts","lines"}){
                auto a=field(start,key);
                if(a && d.at(a)==32 && a+4<off)
                    if(!g.write(g.mem,base+a,empty,sizeof empty))return false;
            }
            auto count=field(start,"spCount");
            if(count && d.at(count)>=4 && d.at(count)<=12)
                if(!g.write(g.mem,base+count,&zero,1))return false;
        }
        return true;
    }
};
std::vector<std::string> queueNames;
U queueAt=0;
bool tutorialSource=false;
bool glareSource=false;
bool instructionSource=false;
bool missionSource=false;
std::string sheetSource;
void init_source(){
    if(std::filesystem::current_path().filename()!="source-jp")return;
    std::ifstream f("../../source/loaded/route.txt");
    std::string n;
    while(f>>n){
        if((n=="@sheets" || n=="@expressions" || n=="@prompts" || n=="@cards" || n=="@remaining" || n=="@reference" || n=="@last" || n=="@meter") &&
           queueNames.size()==2 && queueNames.back()=="1_04_04_08.ks"){
            sheetSource=n;break;
        }
        if(n=="@months" && queueNames.size()==2 && queueNames.back()=="1_04_04_08.ks"){
            missionSource=true;break;
        }
        if(n=="@instructions" && (queueNames.size()==8 || queueNames.size()==5) && queueNames.back()=="4_07_05_03.ks"){
            instructionSource=true;break;
        }
        if((n=="@tutorial"||n=="@glare") && queueNames.size()==2 && queueNames.back()=="1_04_04_08.ks"){
            glareSource=n=="@glare";
            tutorialSource=true;break;
        }
        if(n.size()>28 || !n.ends_with(".ks") || n.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.")!=std::string::npos){
            queueNames.clear();return;
        }
        queueNames.push_back(n);
    }
}
void source_step(KboGuest&g,const View&v,const Bytes&b){
    if(queueAt>=queueNames.size())return;
    try{
        SourceTable tab(b,v.offsets-v.data,v.text-v.data);
        auto n=tab.name();
        if(n!=queueNames[queueAt])return;
        auto next=++queueAt;
        bool linked=false;
        if(!sheetSource.empty() && next==2){
            try{linked=tab.menu_sheets(g,v.base,sheetSource);}catch(...){}
        }else if(missionSource && next==2){
            try{linked=tab.later_missions(g,v.base);}catch(...){}
        }else if(instructionSource && next>1){
            try{linked=tab.signs(g,v.base,next<queueNames.size()?queueNames[next]:"");}catch(...){}
        }else if(next<queueNames.size()){
            try{linked=tab.next(g,v.base,queueNames[next]);}catch(...){}
        }else if(tutorialSource)linked=tab.tutorial_source(g,v.base,glareSource);
        if(auto f=fopen("../../source/loaded/queue.log","a")){
            fprintf(f,"%llu %s %u %u\n",g.frame,n.c_str(),next,linked);fclose(f);
        }
    }catch(...){}
}
}
