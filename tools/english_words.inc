// SPDX-License-Identifier: GPL-2.0-or-later
// Included by english_labels.cpp so that words use the same rasterizer.
// Only the host's copy of a font sheet and matching vertex batches change.
#include <deque>
namespace {
struct Cell { uint16_t x,y,w,h; };
static_assert(sizeof(Cell)==8);
struct Word {
    Cell box;
    std::vector<Cell> cells;
    std::vector<unsigned char> ink;
};
struct Face {
    U width,height,size;
    std::vector<Cell> sample;
    std::vector<Word> words;
};
std::vector<Face> fonts(){
    std::ifstream file("KboWords.dat",std::ios::binary);
    auto read=[&](void* p,size_t n){if(!file.read((char*)p,n))throw 1;};
    std::vector<Face> out;
    try{
        char magic[8];U count;
        read(magic,8);read(&count,4);
        if(memcmp(magic,"KBO829W1",8) || count>16)return {};
        for(U i=0;i<count;++i){
            U hdr[5];read(hdr,sizeof hdr);
            Face face{hdr[0],hdr[1],hdr[2],{},{}};
            if((face.width!=1024 && face.width!=2048) || face.height!=face.width ||
               !face.size || face.size>48 || hdr[3]<40 || hdr[3]>160 || hdr[4]>64)return {};
            auto valid=[&](Cell b){return b.x && b.y && b.h && b.w &&
                b.x+b.w<face.width && b.y+b.h<=face.height;};
            face.sample.resize(hdr[3]);
            read(face.sample.data(),hdr[3]*sizeof(Cell));
            for(auto b:face.sample)if(!valid(b))return {};
            for(U j=0;j<hdr[4];++j){
                Word word; Cell& b=word.box;
                U length,n;
                read(&b,sizeof b);read(&length,4);read(&n,4);
                if(!valid(b) || b.w>512 || b.h>64 || !length || length>50 || n<2 || n>32)return {};
                Label label{{0,0,b.w,b.h,0,0,b.w,b.h,0,0xffffff,0,none,0,0,length},{}};
                label.text.resize(length);
                read(label.text.data(),length*2);
                word.cells.resize(n);
                read(word.cells.data(),n*sizeof(Cell));
                for(auto c:word.cells)if(!valid(c))return {};
                std::vector<unsigned char> pixels(b.w*b.h*4);
                if(!draw(label,pixels.data(),b.w))continue;
                word.ink.resize(b.w*b.h);
                for(size_t k=0;k<word.ink.size();++k)word.ink[k]=pixels[4*k];
                face.words.push_back(std::move(word));
            }
            out.push_back(std::move(face));
        }
        if(file.peek()!=std::char_traits<char>::eof())return {};
    }catch(...){return {};}
    return out;
}

// Match the transparent space between packed glyphs, as well as the ink
// inside them. A different weight or point size has different gutters.
bool recognize(const Face& face,const unsigned char* pixels){
    U found=0;
    for(auto b:face.sample){
        auto row=pixels+face.width*b.y+b.x;
        int gutter=0,ink=0;
        for(int j=0;j<b.h;++j,row+=face.width){
            gutter+=row[-1]>10 || row[b.w]>10;
            for(int k=0;k<b.w;++k)ink+=row[k]>30;
        }
        if(gutter==0 && ink>b.w)++found;
    }
    if(found*5<face.sample.size()*4)return false;
    for(auto& word:face.words){
        auto b=word.box;
        for(int j=b.y;j<b.y+b.h;++j)
            for(int k=b.x;k<b.x+b.w;++k)if(pixels[j*face.width+k])return false;
    }
    return true;
}
thread_local std::map<uintptr_t,const Face*> views;

struct Point {float x,y;};
struct Quad {
    Point low,high;
    bool matches(const Cell& b,float scale)const{
        return std::abs(scale*low.x-b.x)<=1.1f && std::abs(scale*low.y-b.y)<=1.1f &&
               std::abs(scale*high.x-b.x-b.w)<=1.1f && std::abs(scale*high.y-b.y-b.h)<=1.1f;
    }
};
struct Stream {
    const unsigned char *src;
    U bytes,stride,points;
    std::vector<unsigned char>& dst;
    Point get(U i,U offset)const{
        Point v;
        memcpy(&v,src+i*stride+offset,sizeof v);
        return v;
    }
    void set(U i,U offset,Point v){
        memcpy(dst.data()+i*stride+offset,&v,sizeof v);
    }
    // PCSG00829 often submits just one glyph per draw. Recognize a word
    // from adjacent glyphs on the previous redraw of the same line. Only
    // keep coordinates, never pointers into the emulator's vertex memory.
    void single(const Face& face,U xy,U uv){
        Quad tex,pos;
        if(!quad(0,4,uv,tex) || !quad(0,4,xy,pos) ||
           tex.high.x>1.001f || tex.high.y>1.001f || pos.high.x-pos.low.x<2)return;
        // Cached labels submit shadow and foreground one glyph at a time.
        // They can use either face and a local origin. Follow the five
        // name cells in order, allowing repeated draws of the same cell.
        if(face.size==24 || face.size==32){
            thread_local const Face* plate=nullptr;
            thread_local U part=0;
            thread_local Point previous{};
            auto player=std::find_if(face.words.begin(),face.words.end(),[](const Word& w){
                if(w.cells.size()!=5)return false;
                auto c=w.cells[0];
                return (c.x==1171 && c.y==167) || (c.x==1197 && c.y==179) ||
                       (c.x==1089 && c.y==294) || (c.x==1157 && c.y==298);
            });
            if(player!=face.words.end()){
                const float width=pos.high.x-pos.low.x;
                const float delta=pos.low.x-previous.x;
                if(tex.matches(player->cells[0],face.width) && width>=12 &&
                   pos.low.x>=-4 && pos.low.x<180 && pos.low.y>=-5 && pos.low.y<65){
                    plate=&face;
                    part=0;
                }else if(plate==&face && std::abs(pos.low.y-previous.y)<width*.6f){
                    if(part<4 && tex.matches(player->cells[part+1],face.width) &&
                       delta>width*.4f && delta<width*1.6f)++part;
                    else if(!tex.matches(player->cells[part],face.width) || std::abs(delta)>width*.4f)plate=nullptr;
                }else plate=nullptr;
                if(plate==&face){
                    previous=pos.low;
                    auto word=std::find_if(face.words.begin(),face.words.end(),[&](const Word& w){
                        auto c=player->cells[part<2?0:2];
                        return w.cells.size()==(part<2?2:3) && w.cells.front().x==c.x && w.cells.front().y==c.y;
                    });
                    if(word!=face.words.end()){
                        auto b=word->box;
                        U n=U(word->cells.size()),i=part<2?part:part-2;
                        dst.assign(src,src+bytes);
                        for(U j=0;j<4;++j){
                            auto t=get(j,uv);
                            bool bottom=t.y==tex.high.y;
                            U edge=i+(t.x==tex.high.x);
                            set(j,uv,{(b.x+float(b.w)*edge/n)/face.width,(b.y+(bottom?b.h:0))/float(face.width)});
                            float start=pos.low.x-width*i;
                            float y=pos.low.y;
                            if(part==2 || part==4)y-=width*.08f;
                            float x=start+width*(part<2?edge*1.00f:.08f+edge*.97f);
                            set(j,xy,{x,y+(bottom?width*.93f:0.f)});
                        }
                        return;
                    }
                }
            }
        }
        struct Glyph { const Face* face; Quad tex,pos; };
        thread_local std::deque<Glyph> recent;
        thread_local std::deque<Glyph> tail;
        auto same=[&](const Glyph& g){
            return g.face==&face && !memcmp(&g.tex,&tex,sizeof tex) && !memcmp(&g.pos,&pos,sizeof pos);
        };
        if(!tail.empty() && same(tail.front())){
            tail.pop_front();
            dst.assign(src,src+bytes);
            for(U j=0;j<4;++j)set(j,uv,{0,0});
        }else{
            tail.clear();
            const float scale=float(face.width);
            for(const auto& word:face.words){
                const auto n=word.cells.size();
                if(!tex.matches(word.cells[0],scale))continue;
                auto prev=std::find_if(recent.rbegin(),recent.rend(),same);
                if(prev==recent.rend() || size_t(prev-recent.rbegin())+1<n)continue;
                auto first=prev.base()-1;
                Quad rect=pos;
                bool ok=true;
                for(size_t k=1;k<n;++k){
                    const auto& g=first[k];
                    float advance=g.pos.low.x-first[k-1].pos.low.x;
                    float width=g.pos.high.x-g.pos.low.x;
                    if(g.face!=&face || !g.tex.matches(word.cells[k],scale) ||
                       advance<width*.4f || advance>width*2 || g.pos.low.y>=pos.high.y ||
                       g.pos.high.y<=pos.low.y){ ok=false;break; }
                    rect.low.y=std::min(rect.low.y,g.pos.low.y);
                    rect.high.y=std::max(rect.high.y,g.pos.high.y);
                    rect.high.x=g.pos.high.x;
                }
                if(!ok)continue;
                tail.assign(first+1,first+n);
                dst.assign(src,src+bytes);
                auto b=word.box;
                for(U j=0;j<4;++j){
                    auto t=get(j,uv),p=get(j,xy);
                    set(j,uv,{(b.x+(t.x==tex.high.x?b.w:0))/scale,(b.y+(t.y==tex.high.y?b.h:0))/scale});
                    set(j,xy,{p.x==pos.low.x?rect.low.x:rect.high.x,p.y==pos.low.y?rect.low.y:rect.high.y});
                }
                break;
            }
        }
        recent.push_back({&face,tex,pos});
        if(recent.size()>2048)recent.pop_front();
    }
    bool quad(U a,U length,U offset,Quad& q)const{
        q.low=q.high=get(a,offset);
        for(U j=0;j<length;++j){
            auto v=get(a+j,offset);
            if(!std::isfinite(v.x)||!std::isfinite(v.y)||std::abs(v.x)>8192||std::abs(v.y)>8192)return false;
            q.low.x=std::min(q.low.x,v.x);q.low.y=std::min(q.low.y,v.y);
            q.high.x=std::max(q.high.x,v.x);q.high.y=std::max(q.high.y,v.y);
        }
        if(q.low.x==q.high.x || q.low.y==q.high.y)return false;
        U mask=0;
        for(U j=0;j<length;++j){
            auto v=get(a+j,offset);
            if((v.x!=q.low.x && v.x!=q.high.x) || (v.y!=q.low.y && v.y!=q.high.y))return false;
            mask|=1u<<((v.x==q.high.x)+2*(v.y==q.high.y));
        }
        return mask==15;
    }
    // Keep all index, color, transform and depth data. The first quad spans
    // the label. The others sample the transparent corner of the sheet.
    U substitute(const Face& face,U start,U step,U xy,U uv){
        if(points-start<2*step)return 0;
        Quad first;
        if(!quad(start,step,uv,first))return 0;
        float scale=first.high.x<=1.001f && first.high.y<=1.001f?float(face.width):1.f;
        for(auto& word:face.words){
            U n=U(word.cells.size());
            if(points-start<step*n || !first.matches(word.cells[0],scale))continue;
            Quad pos{};
            bool ok=true;
            float previous=0;
            for(U j=0;j<n;++j){
                Quad cell,q;
                if(!quad(start+j*step,step,uv,cell) || !cell.matches(word.cells[j],scale) ||
                   !quad(start+j*step,step,xy,q)){ok=false;break;}
                if(!j)pos=q;
                else {
                    float advance=q.low.x-previous;
                    float width=q.high.x-q.low.x;
                    if(advance<width*.42f || advance>width*1.8f ||
                       q.low.y>=pos.high.y || q.high.y<=pos.low.y){ok=false;break;}
                    pos.high.x=q.high.x;
                    pos.low.y=std::min(pos.low.y,q.low.y);
                    pos.high.y=std::max(pos.high.y,q.high.y);
                }
                previous=q.low.x;
            }
            if(!ok)continue;
            if(dst.empty())dst.assign(src,src+bytes);
            auto b=word.box;
            for(U j=0;j<step;++j){
                U idx=start+j;
                auto t=get(idx,uv);
                bool right=t.x==first.high.x,bottom=t.y==first.high.y;
                set(idx,uv,{(b.x+(right?b.w:0))/scale,(b.y+(bottom?b.h:0))/scale});
                auto opposite=get(start,xy);
                auto anchor=get(start,uv);
                for(U k=1;k<step;++k){
                    auto temp=get(start+k,uv);
                    if(temp.y!=anchor.y){opposite=get(start+k,xy);break;}
                }
                bool flipped=(opposite.y<get(start,xy).y)!=(anchor.y==first.high.y);
                set(idx,xy,{right?pos.high.x:pos.low.x,bottom!=flipped?pos.high.y:pos.low.y});
            }
            for(U j=step;j<step*n;++j)set(start+j,uv,{0,0});
            return step*n;
        }
        return 0;
    }
};
}

extern "C" __declspec(dllexport) const void* kbo_font(uintptr_t view,const void* pixels,U w,U h,U stride,bool alpha){
    try{
        views.erase(view);
        if(!alpha || !view || !pixels || w!=stride || w!=h || (w!=1024 && w!=2048))return pixels;
        static const auto faces=fonts();
        const auto* p=static_cast<const unsigned char*>(pixels);
        for(auto& face:faces)if(w==face.width && recognize(face,p)){
            thread_local std::vector<unsigned char> copy;
            copy.assign(p,p+w*h);
            for(auto& word:face.words){
                auto b=word.box;
                for(U j=0;j<b.h;++j)memcpy(copy.data()+(b.y+j)*w+b.x,word.ink.data()+j*b.w,b.w);
            }
            views.emplace(view,&face);
            return copy.data();
        }
    }catch(...){}
    return pixels;
}

extern "C" __declspec(dllexport) const unsigned char* kbo_batch(uintptr_t view,const unsigned char* src,
        U bytes,U stride,U xy,U uv){
    try{
        auto it=views.find(view);
        if(it==views.end() || !src || stride<16 || stride>256 || bytes>0x200000 ||
           bytes<3*stride+std::max(xy,uv)+8 || xy>stride-8 || uv>stride-8 || (xy<uv+8 && uv<xy+8))return nullptr;
        thread_local std::vector<unsigned char> output;
        output.clear();
        Stream s{src,bytes,stride,1+(bytes-std::max(xy,uv)-8)/stride,output};
        if(s.points==4)s.single(*it->second,xy,uv);
        for(U i=0;i+8<=s.points;){
            U step=s.substitute(*it->second,i,4,xy,uv);
            if(!step)step=s.substitute(*it->second,i,6,xy,uv);
            i+=step?step:1;
        }
        if(!output.empty())return output.data();
    }catch(...){}
    return nullptr;
}
