// Compile the English instructions and original game illustrations into Vita manual pages.
const path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto')
const {execFileSync}=require('node:child_process')
const {chromium}=require('../work/source/render/node_modules/playwright-core')
const {PNG}=require('../work/source/render/node_modules/pngjs')
const work=path.resolve(__dirname,'../work')
const src=path.join(work,'emulator/vita3k/portable/fs/ux0/app/PCSG00829/sce_sys/manual')
const json=p=>JSON.parse(fs.readFileSync(path.join(work,p)))
const book=json('translation/en/manual.en.json'), files=json('source/inventory.json').files
const dest=path.join(work,'source','0.1.4','sce_sys','manual')
const save=process.argv.includes('--write')
const css=`
*{box-sizing:border-box}body{width:960px;height:544px;margin:0;background:#fff9ec;color:#201e24;font:19px/1.3 'Segoe UI';overflow:hidden}
header{background:linear-gradient(108deg,#ffbb37,#f49820);height:82px;position:relative;padding:7px 0 0 42px}
header:after{content:'';position:absolute;bottom:0;left:0;width:100%;height:7px;background:repeating-linear-gradient(-57deg,#191820 0 7px,transparent 7px 13px)}
h1{margin:0;font:46px/1.32 Impact;letter-spacing:.6px;text-transform:uppercase;transform:skewX(-6deg);text-shadow:2px 2px #fff3ce}
header b{position:absolute;right:0;top:0;color:white;background:#191820;padding:21px 35px 21px 55px;clip-path:polygon(25px 0,100% 0,100% 100%,0 100%);font:bold 25px 'Arial Narrow'}
main{position:absolute;top:100px;bottom:34px;left:40px;right:40px}
footer{position:absolute;left:40px;right:40px;bottom:9px;font:bold 12px Arial;letter-spacing:2px;color:#63462e;display:flex;gap:14px;align-items:center}
footer:after{content:'';height:3px;flex:1;background:#e9c592}
p{margin:0;white-space:pre-line}aside{background:#fbe8c2;padding:12px 18px;border-left:6px solid #db5520}
strong{display:block;font: bold 22px 'Arial Narrow';text-transform:uppercase;letter-spacing:.5px;color:#972f12;margin-bottom:4px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}
figure{margin:0;overflow:hidden;position:relative;outline:3px solid #201e24;box-shadow:6px 6px #ffb532}
figure img{position:absolute;width:960px;max-width:none}
.row{display:flex;align-items:center;gap:12px;min-height:48px;padding:5px 9px;border-bottom:1px solid #ddc9a5}
.row b{font:bold 20px 'Arial Narrow';color:#8e2f16;flex:0 0 130px}
.row span{font-size:18px;line-height:1.24}
.toc{display:grid;grid-template-rows:repeat(5,43px);grid-auto-flow:column;grid-auto-columns:1fr;gap:6px 24px;margin-bottom:18px}
.toc div{display:flex;justify-content:space-between;padding:8px 16px;background:#282732;color:white;font:bold 21px 'Arial Narrow'}
.toc b{color:#ffc24c}
.quote{margin:14px 0;color:#963014;font:bold 23px/1.15 'Arial Narrow'}
.steps{display:flex;align-items:center;gap:10px;font:bold 22px 'Arial Narrow';margin:19px 0 25px}
.steps b{flex:1;background:#27242a;color:white;padding:8px 2px;text-align:center}
`
const rows=items=>items.map(([name,desc])=>'<div class="row"><b>'+name+'</b><span>'+desc+'</span></div>').join('')
function layout(m,image){
 const art=(x,y,w,h)=>`<figure style="width:${w}px;height:${h}px"><img style="left:-${x}px;top:-${y}px" src="${image}"></figure>`
 const p=t=>'<p>'+t+'</p>', tip=(body=m.detail)=>'<aside><strong>'+m.note+'</strong>'+body+'</aside>'
 const grid=(a,b,width='1fr 1fr')=>'<section class="grid" style="grid-template-columns:'+width+'"><div>'+a+'</div><div>'+b+'</div></section>'
 const gap='<div style="height:15px"></div>'
 switch(m.page){
 case 2:return '<div class="toc">'+book.slice(1).map(i=>'<div>'+i.title+'<b>'+(i.page+1)+'</b></div>').join('')+'</div>'+tip(m.body)
 case 3:return grid(art(478,119,450,370),'<div style="font-size:18px;line-height:1.26">'+p(m.body)+'<p class="quote">'+m.quote+'</p>'+p(m.tail)+'</div>','450px 1fr')
 case 4:return grid(rows(m.items.slice(0,6)),rows(m.items.slice(6)))+gap+'<aside>'+m.body+'</aside>'
 case 5:case 11:return grid(art(456,119,393,223),'<div style="font-size:20px;margin:5px 0 15px">'+p(m.body)+'</div>'+rows(m.items),'393px 1fr')
 case 6:return grid(art(544,107,240,135)+'<div style="height:12px"></div>'+art(544,282,240,135),'<div style="padding:14px 0;font-size:22px">'+p(m.body)+'<div class="steps"><b>'+m.steps.join('</b> → <b>')+'</b></div>'+p(m.tail)+'</div>','240px 1fr')
 case 7:return grid(art(246,233,468,264),p(m.body)+gap+p(m.tail)+gap+rows(m.items),'468px 1fr')
 case 8:return grid(p(m.body)+gap+p(m.tail),art(456,119,393,223),'1fr 393px')+gap+tip()
 case 9:return p(m.body)+gap+grid(...[[163,m.left],[559,m.right]].map(([x,body],k)=>'<strong>'+(k?'02   Build your taunt':'01   Pick a glare')+'</strong>'+art(x,186,238,134)+gap+'<p style="font-size:17px;line-height:1.23">'+body+'</p>'))
 case 10:return grid(art(246,233,468,264),'<div style="font-size:22px">'+p(m.body)+gap+p(m.tail)+'</div>','468px 1fr')+gap+tip()
 case 12:return grid('<strong>'+m.note+'</strong><div style="font-size:17px">'+p(m.body)+'</div>',p(m.survey)+gap+'<div style="display:flex;gap:60px;align-items:center">'+art(624,192,110,108)+art(779,319,76,100)+'</div>','480px 1fr')+gap+'<aside style="font-size:15px;line-height:1.33">'+p(m.legal)+'</aside>'
 default:throw Error('Missing page template')
 }
}
async function build(){
 const exe=process.env.KBO_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe'
 const browser=await chromium.launch({executablePath:exe,headless:true})
 try {
 const page=await browser.newPage({viewport:{width:960,height:544}})
 if(book.length!==11)throw Error('Check page count')
 const output={}
 for(const [i,m] of book.entries()){
   if(m.page!==i+2)throw Error('Page order')
   const name=String(m.page).padStart(3,'0')+'.png', raw=fs.readFileSync(path.join(src,name))
   if(crypto.createHash('sha256').update(raw).digest('hex')!==files['sce_sys/manual/'+name].sha256) throw Error('Source changed '+name)
   const html='<meta charset="utf-8"><style>'+css+'</style><header><h1>'+m.title+'</h1><b>'+(m.page+1)+'</b></header><main>'+layout(m,'data:image/png;base64,'+raw.toString('base64'))+'</main><footer>KENKA BANCHO OTOME &nbsp; / &nbsp; PS VITA</footer>'
   await page.setContent(html)
   const bottom=await page.evaluate(()=>Math.max(...[...document.querySelectorAll('main *:not(img)')].map(e=>e.getBoundingClientRect().bottom)))
   console.log(name,m.title,'bottom',Math.ceil(bottom),'of 510')
   if(bottom>510) throw Error('Vertical overflow on '+name)
   const data=await page.screenshot()
   const bytes=execFileSync('ffmpeg',['-loglevel','error','-i','pipe:0','-filter_complex','split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=bayer:bayer_scale=4','-frames:v','1','-c:v','png','-f','image2pipe','pipe:1'],{input:data,maxBuffer:4e6})
   const img=PNG.sync.read(bytes)
   if(img.width!==960||img.height!==544||img.colorType!==3||img.depth!==8)throw Error('Pixel format '+img.colorType)
   output[name]=bytes
 }
 if(save){
  fs.mkdirSync(dest,{recursive:true})
  for(const [name,b] of Object.entries(output))fs.writeFileSync(path.join(dest,name),b)
 }else console.log('Dry run. No pages written.')
 } finally{await browser.close()}
}
build().catch(e=>{console.error(e);process.exitCode=1})
