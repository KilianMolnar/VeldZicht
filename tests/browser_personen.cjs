const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const path = require('node:path');
const fs = require('node:fs/promises');
const os = require('node:os');
const assert = require('node:assert/strict');

async function run() {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(),'veldzicht-personen-'));
  const server = spawn(process.env.VELDZICHT_PYTHON || 'python',['-u','server.py','--port','0'],{
    cwd:path.resolve(__dirname,'..'), env:{...process.env,VELDZICHT_DATA:dir}, windowsHide:true,
    stdio:['ignore','pipe','inherit']
  });
  let browser;
  try {
    const [banner] = await once(server.stdout,'data');
    const url = banner.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
    browser = await chromium.launch({executablePath:process.env.VELDZICHT_BROWSER || undefined,
      args:['--enable-unsafe-swiftshader']});
    const page=await browser.newPage();
    const errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    await page.goto(url);
    // The illustrative camera has its own clock, even with a mission at rest.
    const missionBefore = await (await page.request.get(url+'/api/state')).json();
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.click('#layer-button');
    await page.click('#sight-open');
    assert.equal(await page.textContent('#sight-play'),'Afspelen');
    const sight = page.locator('#sight-demo');
    const imageHasWalker = () => page.locator('#sight-frame').evaluate(canvas => {
      const pixels=canvas.getContext('2d').getImageData(0, 155, canvas.width, 55).data;
      for(let i=0;i<pixels.length;i+=4) {
        if(pixels[i]===197 && pixels[i+1]===91 && pixels[i+2]===48) return true;
      }
      return false;
    });
    for(const [t, visible] of [['2',true],['6',false],['10',true]]) {
      await page.fill('#sight-time',t);
      assert.equal(await imageHasWalker(),visible);
      assert.equal((await page.textContent('#sight-status')).startsWith('In beeld'),visible);
    }
    await page.setViewportSize({width:360,height:740});
    assert(await sight.evaluate(el=>el.scrollWidth<=el.clientWidth));
    if(process.env.VELDZICHT_SIGHT_SCREENSHOT) {
      await sight.screenshot({path:process.env.VELDZICHT_SIGHT_SCREENSHOT});
    }
    await page.fill('#sight-time','11.9');
    await page.click('#sight-play');
    await page.waitForFunction(()=>document.querySelector('#sight-play').textContent==='Opnieuw afspelen');
    await page.click('#sight-play');
    await page.waitForFunction(()=>Number(document.querySelector('#sight-time').value)>0 &&
      Number(document.querySelector('#sight-time').value)<12);
    await page.click('#sight-play');
    assert.equal(await page.textContent('#sight-play'),'Afspelen');
    await page.keyboard.press('Escape');
    assert(await sight.isHidden());
    await page.emulateMedia({reducedMotion:'no-preference'});
    await page.click('#layer-button');
    await page.click('#sight-open');
    assert.equal(await page.textContent('#sight-play'),'Pauzeren');
    await page.getByRole('button',{name:'Sluiten',exact:true}).click();
    const missionAfter = await (await page.request.get(url+'/api/state')).json();
    for(const field of ['time','status','found']) assert.deepEqual(missionAfter[field],missionBefore[field]);
    await page.setViewportSize({width:1280,height:720});
    await page.click('[data-nav=instellingen]');
    await page.waitForSelector('#p-walk_speed');
    assert.equal(await page.inputValue('#person-dynamics'),'static');
    await page.selectOption('#person-dynamics','dynamic');
    await page.click('#setup button[type=submit]');
    await page.waitForFunction(()=>location.hash==='#missie');
    await page.click('#play');
    await page.waitForFunction(()=>document.querySelector('#track-age').textContent.includes('Laatst gemelde'));
    await page.click('#layer-button');
    await page.check('#truth');
    await page.waitForFunction(()=>document.querySelector('#truth-person-info').textContent.includes('Profiel'));
    await page.click('#layer-button');
    await page.fill('#truth-person-id','2');
    await page.waitForFunction(()=>document.querySelector('#drone-observations').textContent.includes('Laatste positie'));
    await page.click('#play');
    await page.click('#layer-button');await page.uncheck('#truth');await page.click('#layer-button');
    assert(await page.locator('#truth-person').isHidden());
    await page.click('[data-nav=vergelijken]');
    await page.click('#person-study');
    await page.waitForSelector('#person-study-table tbody tr');
    assert.equal(await page.locator('#person-study-table tbody tr').count(),2);
    assert.deepEqual(errors,[]);
    await page.close();
  } finally {
    const stopped = server.exitCode === null && server.signalCode === null
      ? once(server, 'exit') : Promise.resolve();
    if (server.exitCode === null && server.signalCode === null) server.kill();
    await stopped;
    if (browser) await browser.close();
    if (path.dirname(path.resolve(dir)) === path.resolve(os.tmpdir()) &&
        path.basename(dir).startsWith('veldzicht-personen-')) {
      await fs.rm(dir, {recursive:true, force:true, maxRetries:3, retryDelay:150});
    }
  }
  console.log('Geslaagd: dynamische missie, laatste positie, instructeurskaart en gepaarde proef.');
}
run().catch(err=>{console.error(err);process.exitCode=1;});
