// End-to-end proof. Requires Playwright and an installed Chromium browser.
// No changes are made to the user's running mission.
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs/promises');
const path = require('node:path');
const assert = require('node:assert/strict');

async function main() {
  const root = path.resolve(__dirname, '..');
  const server = spawn(process.env.VELDZICHT_PYTHON || 'python', ['-u', 'server.py', '--port', '0'],
    { cwd: root, windowsHide: true, stdio: ['ignore','pipe','inherit'] });
  let browser;
  try {
    const [banner] = await once(server.stdout, 'data');
    const url = banner.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
    browser = await chromium.launch({ executablePath: process.env.VELDZICHT_BROWSER || undefined,
      args: ['--disable-background-timer-throttling','--enable-unsafe-swiftshader'] });
    const page = await browser.newPage({ viewport: { width: 1440, height: 960 }, deviceScaleFactor: 1 });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    const api = async (p, body) => {
      const response = body === undefined ? await page.request.get(url+'/api/'+p)
        : await page.request.post(url+'/api/'+p, {data:body});
      assert.ok(response.ok(), p+' '+await response.text());
      return response.json();
    };
    const shot = async name => {
      if (process.env.VELDZICHT_IMAGES) {
        await fs.mkdir(process.env.VELDZICHT_IMAGES, { recursive:true });
        await page.screenshot({ path:path.join(process.env.VELDZICHT_IMAGES,name+'.jpg'), quality:86 });
      }
    };
    // Observe where the real HUD paints drone labels, then click that pixel in the 3D view.
    await page.addInitScript(() => {
      const draw = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function(text,x,y,...rest) {
        if(text==='D02' && this.canvas.closest('#scene'))window.droneLabel={x:x+4,y};
        return draw.call(this,text,x,y,...rest);
      };
    });
    await page.goto(url);
    await page.waitForFunction(() => document.querySelector('#fps').textContent.match(/\d+ FPS/), null, {timeout:45000});
    assert.ok(await page.locator('#scene-error').isHidden());
    const gl = await page.locator('#scene canvas').first().evaluate(canvas => {
      const context = canvas.getContext('webgl2');
      const ext = context.getExtension('WEBGL_debug_renderer_info');
      return { width:canvas.width,height:canvas.height,
        renderer:ext ? context.getParameter(ext.UNMASKED_RENDERER_WEBGL) : context.getParameter(context.RENDERER) };
    });
    await shot('beginbeeld');
    const label = await page.evaluate(() => window.droneLabel);
    assert.ok(label,'D02 zichtbaar in het startbeeld');
    await page.locator('#scene canvas').first().click({ position:label });
    assert.match(await page.textContent('#drone-name'),/02/);
    await page.click('#play');
    await page.waitForFunction(() => Number(document.querySelector('#m-found').textContent)>0);
    // Measure display callbacks over real elapsed time with the visible mission rendering.
    const timing = await page.evaluate(() => new Promise(resolve => {
      const intervals=[]; let first=null,previous=null;
      function frame(t) {
        if(first===null)first=t;
        if(previous!==null)intervals.push(t-previous);
        previous=t;
        if(t-first<10000)return requestAnimationFrame(frame);
        const sorted=[...intervals].sort((a,b)=>a-b);
        resolve({ seconds:(t-first)/1000, frames:intervals.length, fps:intervals.length*1000/(t-first),
          p50ms:sorted[Math.floor(sorted.length*.5)],p95ms:sorted[Math.floor(sorted.length*.95)] });
      }
      requestAnimationFrame(frame);
    }));
    console.log(JSON.stringify({browser:browser.version(), ...gl, timing},null,2));
    await page.click('#play');
    await page.waitForFunction(() => document.querySelector('#play').textContent.includes('Hervatten'));
    await shot('missie');
    await page.locator('#fleet button').nth(2).click();
    assert.match(await page.textContent('#drone-name'), /3/);
    for(const camera of ['follow','fpv','free','overview']) {
      await page.click('[data-camera="'+camera+'"]');
      assert.equal(await page.getAttribute('[data-camera="'+camera+'"]','aria-pressed'),'true');
      await page.waitForTimeout(camera==='follow' ? 1000 : 140);
      if(camera==='follow')await shot('volgcamera');
    }
    await page.click('#layer-button');
    for(const option of ['routes','sectors','sensors','labels']) {
      const box=page.locator('[data-option="'+option+'"]');
      await box.setChecked(!(await box.isChecked()));
    }
    await page.check('#truth');
    await page.waitForSelector('#truth-stamp',{state:'visible'});
    await page.uncheck('#truth');
    await page.selectOption('#quality','low');
    await page.click('#layer-button');
    const prior=(await api('state')).time;
    await page.click('#step');
    await page.waitForTimeout(300);
    assert.equal((await api('state')).time,prior+.25);
    // Exercise the documented external Python program while this UI stays open.
    const example=spawn(process.env.VELDZICHT_PYTHON || 'python',
      ['examples/externe_piloot.py','--url',url],{cwd:root,windowsHide:true,stdio:'ignore'});
    const completed=once(example,'exit');
    await page.locator('#fleet button').first().click();
    await page.waitForFunction(() => document.querySelector('#drone-task').textContent.toLowerCase().includes('extern'));
    assert.equal((await completed)[0],0);
    assert.equal((await api('state')).drones[0].mode,'auto');
    await page.click('[data-nav="instellingen"]');
    const schema=await api('schema');
    assert.equal(await page.locator('#parameters input[type=range]').count(),Object.keys(schema.parameters).length);
    await page.selectOption('#scenario','rookfront');
    await page.selectOption('#strategy','baseline');
    await page.click('#setup button[type=submit]');
    await page.waitForFunction(() => document.querySelector('#scenario-name').textContent.toLowerCase().includes('rook'));
    assert.equal((await api('state')).config.smoke,schema.scenarios.rookfront.defaults.smoke);
    await api('reset',{scenario:'veldmeer',time_limit:30});
    await page.click('[data-nav="vergelijken"]');
    await page.waitForTimeout(1000);
    await page.click('#compare');
    await page.waitForFunction(() => document.querySelector('#compare-status').textContent==='Afgerond');
    assert.equal((await api('compare')).runs.length,2);
    await page.click('[data-nav="logboek"]');
    for(const fmt of ['json','csv']) {
      const received=page.waitForEvent('download');
      await page.locator('a[href="/api/export.'+fmt+'"]').click();
      assert.match((await received).suggestedFilename(),new RegExp('\\.'+fmt+'$'));
    }
    await page.click('[data-nav="missie"]');
    await page.click('#reset');
    assert.equal((await api('state')).time,0);
    await page.setViewportSize({width:390,height:844});
    await page.waitForTimeout(350);
    await shot('smal');
    for(const nav of ['missie','instellingen','vergelijken','logboek']) {
      await page.click('[data-nav="'+nav+'"]');
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=window.innerWidth+1),nav);
    }
    assert.deepEqual(errors,[]);
    console.log('Browserbediening, zichtbare externe besturing en exports geslaagd.');
  } finally {
    if(browser)await browser.close();
    server.kill();
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
