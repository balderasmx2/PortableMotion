const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{})
 try{
 const p=await browser.newPage({viewport:{width:1360,height:880}}),errors=[]
 p.on('pageerror',e=>errors.push(String(e)));p.setDefaultTimeout(35000)
 await p.goto(process.argv[2]);await p.waitForSelector('#strip')
 async function render(mode,count){
  await p.click('[data-mode="'+mode+'"]')
  await p.click('#render')
  await p.waitForFunction(n=>document.querySelectorAll('#versions button').length===n||document.querySelector('#progress').textContent.startsWith('Error'),count)
  await p.waitForFunction(()=>document.querySelector('#b').readyState>=2)
  console.log(mode,await p.innerText('#status'))
 }
 await p.fill('#first','9');await p.fill('#last','17')
 await render('smooth',1)
 assert.match(await p.innerText('#status'),/3 rebuilt/)
 await p.click('#native')
 await p.waitForFunction(()=>document.querySelector('#pic')?.naturalWidth===768)
 assert.equal(await p.locator('#frames button').count(),3)
 await p.keyboard.press('a');assert.match(await p.innerText('#head'),/Source F9/)
 await p.keyboard.press('b');assert.match(await p.innerText('#head'),/Rebuilt F9/)
 await p.click('#mark');await p.click('#next');assert.match(await p.innerText('#head'),/F13/)
 await p.goto(process.argv[2]);await p.waitForSelector('#strip')
 await p.click('#lab')
 await p.waitForFunction(()=>document.querySelector('#name').textContent==='Original.mp4'&&document.querySelectorAll('#ref option').length===2)
 await render('conform',1);assert.match(await p.innerText('#status'),/1 rebuilt/)
 await render('transfer',2)
 await p.click('[data-mode=handheld]');await p.selectOption('#profile','documentary')
 await p.selectOption('#format','prores')
 await render('handheld',3);assert.match(await p.getAttribute('#movie','href'),/mov$/)
 await p.click('#play');await p.waitForFunction(()=>document.querySelector('#a').currentTime>.3)
 await p.click('#play')
 await p.screenshot({path:'runs/creative.jpg'})
 await p.setViewportSize({width:375,height:820})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 assert.deepEqual(errors,[]);console.log('PASS')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
