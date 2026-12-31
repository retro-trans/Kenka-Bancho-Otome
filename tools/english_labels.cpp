// SPDX-License-Identifier: GPL-2.0-or-later
// Draw localized interface text into a temporary host-side upload buffer.
// No guest memory writes or copyrighted textures in the language file.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <map>
#include <string>
#include <string_view>
#include <vector>
#pragma comment(lib,"gdi32.lib")

namespace {
using U=uint32_t;
constexpr U none=0xffffffffu;
// Rebuild the paper under a label from the pixels around it: sideways only,
// which keeps ruled lines, or from all four sides.
constexpr U across=0xfffffffeu,around=0xfffffffdu;
struct Key { U width,height,channels,low,high,count; };
static_assert(sizeof(Key)==24);
struct Box {
    U x0,y0,cw,ch,x,y,w,h;
    int angle;
    U ink,background,stroke,left,heavy,length;
};
static_assert(sizeof(Box)==60 && sizeof(wchar_t)==2);
struct Label { Box box; std::wstring text; };
using List=std::vector<Label>;
using Sheets=std::map<std::array<U,3>,std::map<uint64_t,List>>;
Sheets labels(){
    std::ifstream f("KboLettering.dat",std::ios::binary);
    auto read=[&](void* p,size_t n){if(n && !f.read((char*)p,n))throw 1;};
    Sheets out;
    try{
        char magic[8];U count;
        read(magic,8);read(&count,4);
        if(memcmp(magic,"KBO829L2",8) || count>2048)return {};
        for(U i=0;i<count;++i){
            Key k;
            read(&k,sizeof k);
            if(!k.width || k.width>4096 || !k.height || k.height>4096 ||
               (k.channels!=0 && k.channels!=1 && k.channels!=4) || !k.count || k.count>256)return {};
            auto& group=out[{k.width,k.height,k.channels}][k.low|(uint64_t(k.high)<<32)];
            for(U j=0;j<k.count;++j){
                Box b;read(&b,sizeof b);
                if(!b.w || !b.h || b.w>k.width || b.h>k.height ||
                   b.cw>k.width || b.ch>k.height || b.x0>k.width-b.cw || b.y0>k.height-b.ch ||
                   b.x<b.x0 || b.y<b.y0 || b.x>k.width-b.w || b.y>k.height-b.h ||
                   b.x+b.w>b.x0+b.cw || b.y+b.h>b.y0+b.ch || b.length>1600 ||
                   b.angle < -90 || b.angle>90)return {};
                std::wstring text(b.length,L' ');
                read(text.data(),2*b.length);
                group.push_back({b,std::move(text)});
            }
        }
        if(f.peek()!=std::char_traits<char>::eof())return {};
    }catch(...){return {};}
    return out;
}

U checksum(const unsigned char* ptr,size_t n,U state=0){
    static const auto table=[](){
        std::array<U,256> c{};
        for(U i=0;i<256;++i){
            U v=i;
            for(int j=0;j<8;++j)v=(v>>1)^((v&1)?0xedb88320u:0);
            c[i]=v;
        }
        return c;
    }();
    U v=~state;
    for(size_t j=0;j<n;++j)v=(v>>8)^table[(v^ptr[j])&255];
    return ~v;
}

// Generate grayscale glyph coverage with an installed font. Use a separate
// bitmap for each label so a neighboring icon cannot affect text rendering.
struct Canvas {
    HDC dc=CreateCompatibleDC(nullptr);
    HBITMAP bmp=nullptr;
    HGDIOBJ prev=nullptr;
    U* bits=nullptr;
    Canvas(U w,U h){
        BITMAPINFO info{};
        auto& b=info.bmiHeader;
        b.biSize=sizeof b;b.biWidth=LONG(w);b.biHeight=-LONG(h);
        b.biPlanes=1;b.biBitCount=32;b.biCompression=BI_RGB;
        if(dc)bmp=CreateDIBSection(dc,&info,DIB_RGB_COLORS,(void**)&bits,nullptr,0);
        if(bmp)prev=SelectObject(dc,bmp);
    }
    ~Canvas(){
        if(prev)SelectObject(dc,prev);
        if(bmp)DeleteObject(bmp);
        if(dc)DeleteDC(dc);
    }
};
bool draw(const Label& label,unsigned char* dst,U stride){
    const auto& b=label.box;
    Canvas raster(b.w,b.h);
    if(!raster.bits || !raster.prev)return false;
    memset(raster.bits,0,4ull*b.w*b.h);
    HDC dc=raster.dc;
    SetBkMode(dc,TRANSPARENT);
    SetTextColor(dc,RGB(255,255,255));
    std::vector<std::wstring> lines;
    for(size_t p=0;p<=label.text.size();){
        auto end=label.text.find(L'\n',p);
        lines.push_back(label.text.substr(p,end-p));
        if(end==std::wstring::npos)break;
        p=end+1;
    }
    int width=int(b.w),height=int(b.h);
    int radius=b.stroke==none?0:std::clamp(std::min(width,height)/24,1,7);
    int pad=1+radius;
    int row=(height-pad*2)/int(lines.size());
    if(row<1)return false;
    int fontSize=std::min(row,b.heavy?120:50);
    const wchar_t* face=b.heavy?L"Arial Black":L"Segoe UI";
    // An empty label only clears its box.
    while(!label.text.empty()){
        HFONT font=CreateFontW(fontSize,0,0,0,b.heavy?900:700,FALSE,FALSE,FALSE,
            DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,ANTIALIASED_QUALITY,
            DEFAULT_PITCH|FF_DONTCARE,face);
        if(!font)return false;
        auto previous=SelectObject(dc,font);
        int longest=0;
        TEXTMETRICW tm{};
        GetTextMetricsW(dc,&tm);
        std::vector<int> widths;
        for(auto& line:lines){
            SIZE sz{};
            GetTextExtentPoint32W(dc,line.data(),int(line.size()),&sz);
            widths.push_back(sz.cx);
            longest=std::max(longest,int(sz.cx));
        }
        bool fits=longest<=width-2*pad && tm.tmHeight<=row;
        if(fits){
            int top=(height-row*int(lines.size()))/2+(row-tm.tmHeight)/2;
            for(size_t i=0;i<lines.size();++i){
                auto& line=lines[i];
                if(!line.empty())TextOutW(dc,b.left?pad:(width-widths[i])/2,top+int(i)*row,line.data(),int(line.size()));
            }
            GdiFlush();
        }
        SelectObject(dc,previous);
        DeleteObject(font);
        if(fits)break;
        if(--fontSize<4)return false;
    }
    const bool rebuilt=b.background==across || b.background==around;
    if(rebuilt){
        const int left=std::max(int(b.x0),int(b.x)-2),right=std::min(int(b.x0+b.cw)-1,int(b.x+b.w)+1);
        const int top=std::max(int(b.y0),int(b.y)-2),bottom=std::min(int(b.y0+b.ch)-1,int(b.y+b.h)+1);
        const std::vector<unsigned char> old(dst,dst+4*(size_t(bottom)*stride+right+1));
        // Average along each edge so paper grain does not leave streaks. Ruled
        // lines must survive the sideways fill, so it reads single rows.
        const int spread=b.background==around?12:0;
        std::vector<double> side[2],edge[2];
        auto average=[&](int x,int y,int dx,int dy,int ch){
            double sum=0;int n=0;
            for(int i=-spread;i<=spread;++i){
                const int px=x+i*dx,py=y+i*dy;
                if(px<left || px>right || py<top || py>bottom)continue;
                sum+=old[4*(size_t(py)*stride+px)+ch];++n;
            }
            return sum/n;
        };
        for(int y=top;y<=bottom;++y)for(int ch=0;ch<3;++ch){
            side[0].push_back(average(left,y,0,1,ch));side[1].push_back(average(right,y,0,1,ch));
        }
        for(int x=left;x<=right;++x)for(int ch=0;ch<3;++ch){
            edge[0].push_back(average(x,top,1,0,ch));edge[1].push_back(average(x,bottom,1,0,ch));
        }
        auto beside=[&](int k,int y,int ch){return side[k][3*(y-top)+ch];};
        auto beyond=[&](int k,int x,int ch){return edge[k][3*(x-left)+ch];};
        for(int y=int(b.y);y<int(b.y+b.h);++y)for(int x=int(b.x);x<int(b.x+b.w);++x){
            const double u=double(x-left)/(right-left),v=double(y-top)/(bottom-top);
            for(int ch=0;ch<3;++ch){
                double value=(1-u)*beside(0,y,ch)+u*beside(1,y,ch);
                if(b.background==around)
                    value+=(1-v)*beyond(0,x,ch)+v*beyond(1,x,ch)
                        -(1-v)*((1-u)*beside(0,top,ch)+u*beside(1,top,ch))
                        -v*((1-u)*beside(0,bottom,ch)+u*beside(1,bottom,ch));
                dst[4*(size_t(y)*stride+x)+ch]=static_cast<unsigned char>(std::clamp(value+.5,0.,255.));
            }
        }
    }
    const double angle=b.angle*0.017453292519943295;
    const double c=std::cos(angle),s=std::sin(angle);
    const double cx=b.x+width*.5,cy=b.y+height*.5;
    const double ex=.5*(width*std::abs(c)+height*std::abs(s));
    const double ey=.5*(height*std::abs(c)+width*std::abs(s));
    auto mask=[&](int x,int y)->U{
        return x<0||x>=width||y<0||y>=height?0:raster.bits[y*width+x]&255;
    };
    for(int py=std::max(int(b.y0),int(cy-ey));py<std::min(int(b.y0+b.ch),int(std::ceil(cy+ey)));++py)
    for(int px=std::max(int(b.x0),int(cx-ex));px<std::min(int(b.x0+b.cw),int(std::ceil(cx+ex)));++px){
        int x=int(std::floor(c*(px+.5-cx)+s*(py+.5-cy)+width*.5));
        int y=int(std::floor(c*(py+.5-cy)-s*(px+.5-cx)+height*.5));
        if(x<0||x>=width||y<0||y>=height)continue;
        auto p=dst+4*(py*stride+px);
        U a=mask(x,y),bg=b.background;
        if(radius && a<255){
            U m=0;
            for(int j=-radius;j<=radius && m<90;++j)
                for(int k=-radius;k<=radius && m<90;++k)
                    if(j*j+k*k<=radius*radius)m=std::max(m,mask(x+k,y+j));
            if(m>=90)bg=b.stroke;
        }
        for(int ch=0;ch<3;++ch){
            U shift=(2-ch)*8;
            U fg=b.ink>>shift&255,base=bg>>shift&255;
            if(rebuilt)base=p[ch];
            p[ch]=static_cast<unsigned char>(bg==none?fg:(a*fg+(255-a)*base+127)/255);
        }
        p[3]=static_cast<unsigned char>(bg==none?a:255);
    }
    return true;
}
}

// The upload is synchronous. Keep the scratch copy alive for the calling
// render thread until the next upload. Do not replace exports or cache keys.
extern "C" __declspec(dllexport) const void* kbo_letters(const unsigned char* raw,
    const void* palette,const void* linear,U w,U h,U stride,uint64_t native){
    try{
        static const Sheets data=labels();
        if(!raw || !linear || stride!=w)return linear;
        const List* group=nullptr;
        if(native){
            auto shape=data.find({w,h,0});
            if(shape!=data.end()){
                auto it=shape->second.find(native);
                if(it!=shape->second.end())group=&it->second;
            }
        }
        if(!group){
            U channels=palette?1:4;
            auto shape=data.find({w,h,channels});
            if(shape==data.end())return linear;
            U crc=checksum(raw,w>=512 && h>=512 && palette ? 65536 : size_t(w)*h*channels);
            if(palette)crc=checksum((const unsigned char*)palette,1024,crc);
            auto it=shape->second.find(crc);
            if(it==shape->second.end())return linear;
            group=&it->second;
        }
        thread_local std::vector<unsigned char> scratch;
        scratch.resize(size_t(w)*h*4);
        memcpy(scratch.data(),linear,scratch.size());
        for(const auto& item:*group)draw(item,scratch.data(),stride);
        return scratch.data();
    }catch(...){return linear;}
}

namespace {
// Credits are text only. No audio data or media files are opened.
struct Credit {
    U first,last,x,y,w,h,length;
    std::vector<unsigned char> luma;
};
using Credits=std::array<std::vector<Credit>,3>;
Credits credit_data(){
    std::ifstream f("KboCredits.dat",std::ios::binary);
    auto read=[&](void* p,size_t n){if(!f.read((char*)p,n))throw 1;};
    Credits movies;
    try{
        char magic[8];read(magic,8);
        if(memcmp(magic,"KBO829C1",8))return {};
        for(auto& movie:movies){
            U n;read(&n,4);
            if(n>300)return {};
            for(U j=0;j<n;++j){
                U p[7];read(p,sizeof p);
                Credit c{p[0],p[1],p[2],p[3],p[4],p[5],p[6],{}};
                if(!c.w || !c.h || c.w>960 || c.h>544 || c.x>960-c.w || c.y>544-c.h ||
                   ((c.w|c.h|c.x|c.y)&1) || c.first>=c.last || !c.length || c.length>800)return {};
                Label title{{0,0,c.w,c.h,0,0,c.w,c.h,0,0xffffff,0,none,0,0,c.length},{}};
                title.text.resize(c.length);
                read(title.text.data(),2*c.length);
                std::vector<unsigned char> rgba(4*c.w*c.h);
                if(!draw(title,rgba.data(),c.w))continue;
                c.luma.resize(c.w*c.h);
                for(U i=0;i<c.w*c.h;++i)c.luma[i]=static_cast<unsigned char>(16+(219*rgba[4*i]+127)/255);
                movie.push_back(std::move(c));
            }
        }
        return movies;
    }catch(...){return {};}
}
std::atomic<uint64_t> film{3ull<<32};
U movie_id(const char* filename){
    std::string_view path(filename);
    path.remove_prefix(path.find_last_of("/\\")+1);
    U id=path=="opening.mp4"?0:path=="ending.mp4"?1:path=="comped.mp4"?2:3;
    return id;
}
void overlay(U id,U frame,unsigned char* nv12,int pitch,int height,bool planar){
    if(id>=3 || !nv12 || pitch<960 || pitch>1920 || height<544 || height>1088 || ((height|pitch)&1))return;
    static const Credits movies=credit_data();
    // The three retail video streams have time base 1/30000 and a
    // constant 1001 ticks per picture. Leave the decoder clock unchanged.
    for(const auto& c:movies[id]){
        if(frame<c.first || frame>=c.last)continue;
        for(U y=0;y<c.h;++y)
            memcpy(nv12+pitch*(c.y+y)+c.x,c.luma.data()+c.w*y,c.w);
        for(U y=0;y<c.h/2;++y){
            auto p=nv12+pitch*height+((pitch*(c.y/2+y)+c.x)>>U(planar));
            memset(p,128,c.w>>U(planar));
            if(planar)memset(p+pitch*height/4,128,c.w/2);
        }
    }
}
}
extern "C" __declspec(dllexport) void kbo_credits(const char* filename,uint64_t pts,
        unsigned char* nv12,size_t bytes){
    if(filename && bytes==960*544*3/2 && pts<=6624618)
        overlay(movie_id(filename),U(pts/1001),nv12,960,544,false);
}
extern "C" __declspec(dllexport) void kbo_movie(const char* filename){
    if(filename && std::string_view(filename).ends_with(".mp4"))
        film.store(uint64_t(movie_id(filename))<<32);
}
extern "C" __declspec(dllexport) void kbo_picture(unsigned char* data,int pitch,int height,bool planar){
    auto current=film.fetch_add(1);
    overlay(U(current>>32),U(current),data,pitch,height,planar);
}

#include "english_words.inc"
