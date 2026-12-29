// usage: node render.js jobs.json  ; jobs: {layout:'../hospital_layout.json', jobs:[{out,..}]}
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{
  const spec=JSON.parse(fs.readFileSync(process.argv[2]));
  const L=JSON.parse(fs.readFileSync(spec.layout));
  const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--allow-file-access-from-files']});
  const p=await b.newPage({viewport:{width:1700,height:1100}});
  p.on('pageerror',e=>console.log('PAGEERR',e.message));p.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text())});
  await p.goto('file://'+__dirname+'/scene3.html');await p.waitForFunction('window.READY',{timeout:30000});
  for(const j of spec.jobs){
    if(j.frameFile){j.frame=JSON.parse(fs.readFileSync(j.frameFile));}
    await p.setViewportSize({width:j.w||1600,height:j.h||1000});
    await p.evaluate(([L,j])=>window.renderJob(L,j),[L,j]);
    await p.locator('canvas').screenshot({path:j.out});console.log('wrote',j.out);
  }
  await b.close();
})();
