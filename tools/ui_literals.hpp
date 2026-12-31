// Original UI labels in the Japanese interpreter, before the story loads.
// Record only printed Japanese literals, never the surrounding script or VM.
namespace {
void ui_literals(KboGuest &g){
    if(g.frame<70 || g.frame>510 || g.frame%12!=0)return;
    static std::set<std::string> seenWords;
    static Bytes d(0x40000);
    for(U addr=0x8c100000;addr<0x8c480000;addr+=U(d.size())){
        if(!g.read(g.mem,d.data(),addr,U(d.size())))continue;
        for(U i=8;i+4<d.size();++i){
            if(d[i]<0xe3||d[i]>0xef||d[i+1]<128||d[i+1]>=192||d[i+2]<128||d[i+2]>=192)continue;
            U a=i,end=i,kana=0;
            while(a>8 && i-a<42 && d[a-1]>=32 && d[a-1]<127)--a;
            U len=0;
            memcpy(&len,d.data()+a-4,4);
            auto limit=a+(len>=3 && len<=470 ? len : 470);
            while(end<limit && end+3<d.size()){
                if(d[end]>=0xe3 && d[end]<=0xef && (d[end+1]&192)==128 && (d[end+2]&192)==128){
                    ++kana;end+=3;
                }else if((d[end]>=32&&d[end]<127)||d[end]==10||d[end]==13)++end;
                else break;
            }
            i=std::max(i,end-1);
            if(!kana||end+3>=d.size()||(d[end]!=0 && end-a!=len && d[end]!=16))continue;
            std::string word((const char*)&d[a],end-a);
            for(char &c:word)if(c=='\n'||c=='\r')c='|';
            if(!seenWords.insert(word).second)continue;
            if(auto f=fopen("../../source/loaded/menu-literals.tsv","a")){
                fprintf(f,"%llu\t%08x\t%s\n",g.frame,addr+a,word.c_str());
                fclose(f);
            }
        }
    }
}
}
