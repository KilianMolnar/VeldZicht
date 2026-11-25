// Isolated end-to-end Dronebouwer verification with a real Chromium + Python server.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const fs=require('node:fs/promises'),os=require('node:os'),path=require('node:path'),assert=require('node:assert/strict');
async function main(){
  const temp=await fs.mkdtemp(path.join(os.tmpdir(),'veldzicht-builder-'));
  const root=process.env.VELDZICHT_ROOT?path.resolve(process.env.VELDZICHT_ROOT):path.resolve(__dirname,'..');
  const server=spawn(process.env.VELDZICHT_PYTHON||'python',['-u','server.py','--port','0'],{cwd:root,env:{...process.env,VELDZICHT_DATA:temp},windowsHide:true,stdio:['ignore','pipe','inherit']});
  let browser;
  try{
    const [banner]=await once(server.stdout,'data'),url=banner.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
    browser=await chromium.launch({executablePath:process.env.VELDZICHT_BROWSER||undefined,args:['--enable-unsafe-swiftshader']});
    const page=await browser.newPage({viewport:{width:1440,height:1050}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
    const api=async(p,body)=>{const r=body===undefined?await page.request.get(url+'/api/'+p):await page.request.post(url+'/api/'+p,{data:body});assert(r.ok(),p+': '+await r.text());return r.json();};
    const shot=async name=>{if(process.env.VELDZICHT_IMAGES){await fs.mkdir(process.env.VELDZICHT_IMAGES,{recursive:true});await page.screenshot({path:path.join(process.env.VELDZICHT_IMAGES,name+'.png'),fullPage:true});}};
    await page.goto(url+'/#dronebouwer');
    await page.waitForSelector('#build-validation.validation-ok');
    assert.equal(await page.locator('#build-preview canvas').count(),1);
    assert.equal(await page.locator('[name="build-frame"]').count(),3);
    assert.equal(await page.locator('[data-mount]').count(),1);
    await page.selectOption('[data-mount="front"]','thermal');
    await page.waitForSelector('#build-validation.validation-error');
    assert(await page.locator('#build-save').isDisabled());
    assert.match(await page.textContent('#build-validation'),/Ongeschikte/);
    await page.selectOption('#build-library','inspect');
    await page.waitForSelector('#build-validation.validation-ok');
    await page.selectOption('[data-mount="belly"]','lidar');
    await page.waitForSelector('#build-validation.validation-error');
    assert.match(await page.textContent('#build-validation'),/Sensorlast/);
    await page.selectOption('[data-mount="belly"]','wide');
    await page.waitForSelector('#build-validation.validation-ok');
    await page.fill('#build-name','Inspectieteam proef');await page.locator('#build-name').blur();
    await page.waitForFunction(()=>!document.querySelector('#build-save').disabled);
    await page.click('#build-save');
    await page.waitForFunction(()=>document.querySelector('#build-feedback').textContent.includes('opgeslagen'));
    const id=await page.inputValue('#build-library');assert.match(id,/^[a-f0-9]{32}$/);
    await page.click('#build-copy');
    await page.waitForFunction(()=>document.querySelector('#build-feedback').textContent.includes('Kopie'));
    const copy=await page.inputValue('#build-library');assert.notEqual(copy,id);
    await page.click('#build-delete');
    await page.waitForFunction(()=>document.querySelector('#build-feedback').textContent.includes('Verwijderd'));
    assert(!(await api('equipment')).saved[copy]);
    await page.selectOption('#build-compare-a','scout');await page.selectOption('#build-compare-b',id);
    await page.waitForFunction(()=>document.querySelector('#build-comparison tbody').textContent.includes('Inspectieteam proef'));
    await shot('dronebouwer');
    const canvas=page.locator('#build-preview canvas'),bounds=await canvas.boundingBox();
    await page.mouse.move(bounds.x+80,bounds.y+80);await page.mouse.down();await page.mouse.move(bounds.x+180,bounds.y+135,{steps:8});await page.mouse.up();await canvas.press('ArrowRight');
    await page.click('[data-nav="instellingen"]');
    await page.waitForSelector('#fleet-assignments select');
    assert.equal(await page.locator('#fleet-assignments select').count(),8);
    await page.selectOption('#fleet-loadout',id);await page.click('#fleet-apply');
    await page.selectOption('#fleet-assignments select >> nth=0','night');
    await page.selectOption('#scenario','aanslag');await page.click('#setup button[type="submit"]');
    await page.waitForFunction(()=>document.querySelector('#scenario-name').textContent.includes('Aanslag'));
    let state=await api('state');assert.equal(state.config.fleet[0].name,'Zoeken bij weinig licht');assert.equal(state.config.fleet[1].name,'Inspectieteam proef');
    assert.equal(await page.locator('#fleet-equipment tbody tr').count(),8);
    await page.locator('#fleet-equipment tbody button').nth(1).click();
    assert.match(await page.textContent('#drone-name'),/02/);
    const config=structuredClone(state.config);
    await page.locator('#fleet button').nth(1).click();
    await page.waitForFunction(()=>document.querySelector('#drone-sensors').textContent.includes('Inspectieteam proef'));
    await page.selectOption('#drone-sensors .sensor-select','belly');await page.locator('#drone-sensors .sensor-select').blur();
    await page.waitForFunction(()=>document.querySelector('#drone-sensors .sensor-select').value==='belly');
    await page.locator('#drone-sensors input[data-slot="belly"]').uncheck();await page.locator('#drone-sensors input[data-slot="belly"]').blur();
    await page.waitForTimeout(350);state=await api('state');assert.equal(state.drones[1].active_sensor,'belly');assert.equal(state.drones[1].sensors[1].enabled,false);
    // Freeze a short controlled run, edit/delete its library item, then finish and seek the replay.
    await api('reset',{...config,time_limit:30,rate:16});
    await api('equipment/save',{id,name:'Gewijzigde bibliotheek',frame:'light',sensors:[{type:'wide',slot:'front'}]});
    await api('equipment/delete',{id});
    await api('start',{});
    await page.waitForFunction(()=>document.querySelector('#run-status').textContent==='Afgerond',null,{timeout:30000});
    state=await api('state');assert.equal(state.config.fleet[1].name,'Inspectieteam proef');assert(state.metrics.found>0);
    await page.click('#replays');await page.waitForSelector('[data-k="time"]:not([disabled])');
    await page.selectOption('[data-k="drone"]','2');assert.match(await page.textContent('[data-k="equipment"]'),/Inspectieteam proef/);
    assert.match(await page.textContent('[data-k="notice"]'),/0 s/);
    assert.match(await page.textContent('[data-k="observations"]'),/Nog geen/);
    await page.locator('[data-k="time"]').evaluate(el=>{el.value=el.max;el.dispatchEvent(new Event('input',{bubbles:true}));});
    await page.waitForFunction(()=>document.querySelector('[data-k="notice"]').textContent.includes('30 s'));
    assert.match(await page.textContent('[data-k="equipment"]'),/Zoomcamera/);
    await shot('dronebouwer-replay');await page.locator('dialog[open] form button').click();
    for(const width of [320,390,768,1024,1440]){
      await page.setViewportSize({width,height:900});
      for(const nav of ['dronebouwer','instellingen','missie','logboek']){
        await page.click('[data-nav="'+nav+'"]');await page.waitForTimeout(200);
        const overflow=await page.evaluate(()=>({width:document.documentElement.scrollWidth,items:[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1&&el.clientWidth>0).map(el=>[el.tagName,el.id,el.className,el.getBoundingClientRect().right]).slice(0,20)}));
        if(overflow.width>width+1){await shot('overflow-'+width);console.log(overflow);}
        assert(overflow.width<=width+1,nav+' overflows '+width);
      }
    }
    await page.click('[data-nav="missie"]');await page.click('#reset');await page.waitForFunction(()=>document.querySelector('#run-status').textContent==='Gereed');
    const example=spawn(process.env.VELDZICHT_PYTHON||'python',['examples/dronebouwer.py','--url',url,'--wait','1'],{cwd:root,windowsHide:true,stdio:'pipe'});
    let exampleOutput='';example.stdout.on('data',b=>exampleOutput+=b);example.stderr.on('data',b=>exampleOutput+=b);
    const [code]=await once(example,'exit');assert.equal(code,0,exampleOutput);
    await page.locator('#fleet button').first().click();await page.waitForFunction(()=>document.querySelector('#drone-sensors').textContent.includes('Python inspectiedrone'));
    assert.equal((await api('state')).drones[0].sensors[1].enabled,false);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),checks:'3D builder, validation, CRUD, comparison, assignment, runtime sensor, immutable replay, reset, 20 responsive states',status:'passed'},null,2));
  }finally{if(browser)await browser.close();server.kill();/* Test data retained under OS temp for diagnosis. */}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
