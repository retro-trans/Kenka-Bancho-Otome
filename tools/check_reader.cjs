const {chromium}=require('../work/source/render/node_modules/playwright-core')
const path=require('node:path'),{pathToFileURL}=require('node:url')
const root=path.resolve(__dirname,'../work')
async function test(){
 const browser=await chromium.launch({executablePath:process.env.KBO_CHROME||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try{
 const page=await browser.newPage({viewport:{width:1080,height:850}})
 page.setDefaultTimeout(12000)
 await page.goto(pathToFileURL(path.join(root,'output/PCSG00829-English-0.1.5.html')).href)
 await page.waitForSelector('#who')
 const report=await page.evaluate(async()=>{
  const errors=[]
  for(let group=0;group<3;group++){
    choose(group)
    for(let i=0;i<modes[group].length;i++){
      go(i)
      await q('still').decode()
      if(q('still').naturalWidth!==960)errors.push([group,i,'image'])
      if(group===0&&q('caption').clientHeight>140)errors.push([group,i+1,q('caption').clientHeight])
      if(group===1&&q('details').offsetHeight>544)errors.push([group,i+1,'overflow'])
    }
  }
  choose(0);go(0)
  return {counts:modes.map(a=>a.length),errors}
 })
 console.log(report)
 if(report.errors.length)process.exitCode=1
 await page.keyboard.press('ArrowRight')
 if(await page.locator('#page').textContent()!=='2 / 102')throw Error('Next')
 await page.keyboard.press('Space')
 if(await page.locator('#caption').isVisible())throw Error('Original')
 await page.keyboard.press('ArrowLeft')
 if(process.argv.includes('--write')){
   for(const [group,index] of [[0,0],[0,54],[1,2],[2,2]]){
     await page.evaluate(async([a,b])=>{choose(a);go(b);await q("still").decode()},[group,index])
     await page.screenshot({path:path.join(root,'source/0.1.4/reader-'+group+'-'+index+'.png')})
   }
 }
 }finally{await browser.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})


