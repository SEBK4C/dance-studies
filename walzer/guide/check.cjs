const p=require('puppeteer-core');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const files=['Walzer.html','desk-chat.html'];
if(fs.existsSync('build/Walzer-Bela.html'))files.push('Walzer-Bela.html');
fs.mkdirSync('build/demo/assets',{recursive:true});
(async()=>{let b=await p.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--disable-dev-shm-usage']})
try{
for(let file of files){
let page=await b.newPage();let errors=[];page.on('pageerror',err=>errors.push(err));page.on('console',m=>{if(m.type()=='error')console.error(m.text())});
await page.setViewport({width:1152,height:806,deviceScaleFactor:1.75});
await page.goto('file://'+process.cwd()+'/build/'+file);
await page.waitForFunction(()=>document.querySelector('#status').hidden,{timeout:5000});
console.log(file,await page.evaluate(()=>[document.body.scrollHeight,document.body.scrollWidth,document.querySelector('#action').textContent]));
async function snap(key){if(file===files.at(-1))await page.screenshot({path:'build/demo/assets/'+key+'.png',fullPage:true})}
assert.equal(await page.$$eval('#who option',opts=>opts.length),40);
assert.equal(await page.$$eval('#cue option',opts=>opts.length),39);
await snap('start');await page.select('#who','21');await page.click('nav button:nth-of-type(2)');await snap('part');
await page.click('nav button:nth-of-type(6)');await page.select('#cue','23');await page.$eval('#seek',e=>{e.value=141.9;e.dispatchEvent(new Event('input'))});await snap('wheel');
await page.click('nav button:nth-of-type(9)');await page.select('#who','3');await page.select('#cue','38');await snap('fork');
console.log(await page.evaluate(()=>[document.querySelector('#bar').textContent,document.querySelector('#doubt').textContent]))
await page.click('#source');await page.waitForSelector('#detail',{visible:true});await page.click('#close');await page.click('#back');await page.click('#play');await page.waitForFunction(()=>Number(document.querySelector('#seek').value)>260.17);await page.click('#play')
console.log('After playback',await page.$eval('#seek',e=>e.value))
await page.select('#tempo','bela');
await page.select('#rate','.5');
await page.select('#cue','38');
await page.click('#play');
await page.waitForFunction(()=>Number(document.querySelector('#seek').value)>268.26,{timeout:3500});
await page.click('#play');
if(file.includes('Bela')) assert.ok(await page.evaluate(()=>audio.currentTime>213.1&&audio.paused));
const csv=await page.evaluate(async()=>{
 let saved;
 const before=URL.createObjectURL;
 URL.createObjectURL=raw=>{saved=raw;return before(raw)};
 HTMLAnchorElement.prototype.click=function(){};
 document.querySelector('#download').click();
 return await saved.text();
});
assert.ok(csv.includes('"A4","1a"')&&csv.includes('"A4","9d"'));
assert.equal(errors.length,0);
await page.setViewport({width:390,height:900,deviceScaleFactor:1});await snap('mobile')
console.log('mobile',await page.evaluate(()=>[document.body.scrollHeight,document.body.scrollWidth]));
assert.ok(await page.evaluate(()=>document.body.scrollWidth<=390));await page.close()
}
}finally{await b.close()}})().catch(e=>{console.error(e);process.exit(1)})
