// Decode game-provided Vita UI sprites as individual PNGs for reading.
const fs=require('node:fs'), path=require('node:path')
const {PNG}=require('../work/source/render/node_modules/pngjs')
const src=path.resolve(__dirname,'../work/source/loaded')
const [key,...numbers]=process.argv.slice(2)
const panel=JSON.parse(fs.readFileSync(path.join(src,'panels.json'),'utf8'))[key]
if(!panel)throw Error('Refresh panel_index.py and supply a panel name')
const data=fs.readFileSync(path.join(src,panel.file))
const dest=path.join(src,'decoded')
function morton(x,y,w,h) {
    let address=0,bit=1
    while(w>1||h>1){
        if(h>1){address+=(y&1)*bit;bit*=2;y>>=1;h>>=1}
        if(w>1){address+=(x&1)*bit;bit*=2;x>>=1;w>>=1}
    }
    return address
}
for(const code of Object.keys(panel.icons)){
    if(!numbers.includes('--all')&&!numbers.includes(String(Number(code))))continue
    const t=panel.icons[code], [left,top,width,height]=t.rect, [w,h]=t.dims
    const img=new PNG({width,height})
    if(t.pixels[1]!==w*h*(t.type==='RGBA8_SW'?4:1))throw Error(t.src)
    for(let y=0;y<height;++y)for(let x=0;x<width;++x){
        let m=morton(x+left,y+top,w,h),dst=4*(x+y*width)
        if(t.type==='L8_SW'){
            img.data.writeUInt32BE(0x01010100*data[t.pixels[0]+m]+255,dst)
        }else if(t.type==='A8_SW'){
            img.data.writeUInt32BE(0xffffff00+data[t.pixels[0]+m],dst)
        }else{
            let p=t.palette?t.palette[0]+data[t.pixels[0]+m]*4:t.pixels[0]+m*4
            data.copy(img.data,dst,p,p+4)
        }
    }
    const file=path.join(dest,key+'-'+code+'.png')
    console.log(file,width,height)
    if(numbers.includes('--write')){
        fs.mkdirSync(dest,{recursive:true})
        fs.writeFileSync(file,PNG.sync.write(img))
    }
}
