// usage: node shot.mjs file.svg out.png [seconds] [width] [dsf]   (checks the SVG as an <img>, the way GitHub shows it)
import {createRequire} from 'module';import fs from 'fs';const {chromium}=createRequire(import.meta.url)('playwright');
const [f,o,t='1',w='1200',d='1']=process.argv.slice(2);const b=await chromium.launch(),p=await b.newPage({viewport:{width:+w,height:Math.round(w*.6)},deviceScaleFactor:+d});
await p.goto('file://'+f.replace(/[^/]*$/,''),{waitUntil:'commit'}).catch(()=>{});await p.setContent(`<body style="margin:0"><img src="file://${f}" style="width:100%">`);await p.waitForFunction(()=>document.images[0].naturalWidth>0);
for(const[i,s]of t.split(',').entries()){await p.waitForTimeout(s*1000);await p.screenshot({path:o.replace('.png',(i||'')+'.png')})}await b.close();
