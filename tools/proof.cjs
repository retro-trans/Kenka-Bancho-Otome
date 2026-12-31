// Local QA contact sheets. Keep screenshots and Japanese text under work/ui.
const {createCanvas,loadImage}=require('../work/source/render/node_modules/@napi-rs/canvas')
const fs=require('node:fs'),path=require('node:path')
const dir=process.argv[2]
const rows=JSON.parse(fs.readFileSync(path.join(dir,'pages.json')))
async function render(){
  for(let n=0; n<rows.length; n+=16){
    const c=createCanvas(1240,8*142),g=c.getContext('2d')
    g.font='bold 16px Arial'
    for(let k=0;k<16 && n+k<rows.length;k++){
      const img=await loadImage(path.join(dir,rows[n+k].frame))
      const x=Math.floor(k/8)*620, y=k%8*142
      g.fillStyle='#181c26';g.fillRect(x,y,620,142)
      g.drawImage(img,180,378,710,166,x+38,y,582,136)
      g.fillStyle='white';g.fillText(String(n+k+1),x+4,y+30)
    }
    console.log('sheet',n+1,rows[n].frame)
    if(process.argv.includes('--write'))fs.writeFileSync(path.join(dir,'proof-'+(n+1)+'.png'),c.toBuffer('image/png'))
    else break
  }
}
render().catch(e=>{console.error(e);process.exitCode=1})
