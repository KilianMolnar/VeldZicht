// Real browser frame-interval measurement. No simulated FPS numbers.
const {chromium}=require('playwright'),{spawn}=require('node:child_process'),{once}=require('node:events');
const fs=require('node:fs/promises'),os=require('node:os'),path=require('node:path');
async function main(){
  const data=await fs.mkdtemp(path.join(os.tmpdir(),'veldzicht-fps-'));
  const server=spawn(process.env.VELDZICHT_PYTHON||'python',['-u','server.py','--port','0'],{cwd:path.resolve(__dirname,'..'),env:{...process.env,VELDZICHT_DATA:data},windowsHide:true,stdio:['ignore','pipe','inherit']});let browser;
  try{
    const [banner]=await once(server.stdout,'data'),url=banner.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
    browser=await chromium.launch({executablePath:process.env.VELDZICHT_BROWSER||undefined,args:['--enable-unsafe-swiftshader','--disable-background-timer-throttling']});
    const page=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
    await page.goto(url);await page.waitForFunction(()=>/\d+ FPS/.test(document.querySelector('#fps').textContent),null,{timeout:45000});
    const api=async(p,b)=>{const r=await page.request.post(url+'/api/'+p,{data:b});if(!r.ok())throw Error(await r.text());return r.json();};
    const results=[];
    for(const quality of ['low','medium']){
      await api('reset',{scenario:'veldmeer',seed:42,drones:8,victims:500,time_limit:60,fleet:[]});
      await page.click('#layer-button');await page.selectOption('#quality',quality);await page.click('#layer-button');
      await api('start',{});await page.waitForTimeout(5000);
      const measurement=await page.evaluate(()=>new Promise(resolve=>{const spans=[];let first,last;function frame(t){first??=t;if(last!==undefined)spans.push(t-last);last=t;if(t-first<10000)return requestAnimationFrame(frame);const sorted=[...spans].sort((a,b)=>a-b),canvas=document.querySelector('#scene canvas'),gl=canvas.getContext('webgl2'),ext=gl.getExtension('WEBGL_debug_renderer_info');resolve({seconds:(t-first)/1000,frames:spans.length,fps:spans.length*1000/(t-first),p50ms:sorted[Math.floor(sorted.length*.5)],p95ms:sorted[Math.floor(sorted.length*.95)],canvas:[canvas.width,canvas.height],renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)});}requestAnimationFrame(frame);}));
      await api('pause',{});results.push({quality,...measurement});
    }
    console.log(JSON.stringify({date:'2026-11-10',browser:browser.version(),viewport:[1440,960],scenario:'veldmeer',seed:42,drones:8,victims:500,rate:1,results},null,2));
  }finally{if(browser)await browser.close();server.kill();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
