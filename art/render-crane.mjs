// Films the 3D crane into data frames for paint.py. usage: node render-crane.mjs <three dir> <out dir> [frames]
import {createRequire} from 'module';import http from 'http';import fs from 'fs';import path from 'path';
const {chromium}=createRequire(import.meta.url)('playwright');
const [three,out,n=36]=process.argv.slice(2),here=path.dirname(new URL(import.meta.url).pathname);fs.mkdirSync(out,{recursive:true});
const srv=http.createServer((q,s)=>{const u=q.url.split('?')[0],f=u.startsWith('/three/')?path.join(three,u.slice(7)):path.join(here,'crane.html');s.setHeader('content-type',f.endsWith('.js')?'text/javascript':'text/html');fs.createReadStream(f).pipe(s)}).listen(0);
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']}),p=await b.newPage();p.on('pageerror',e=>console.log(e));p.on('console',m=>m.type()=='error'&&console.log(m.text()));
await p.goto(`http://localhost:${srv.address().port}/?w=1800&h=1080`);await p.waitForFunction('window.ready');
for(let i=0;i<n;i++){const d=await p.evaluate(([i,n])=>frame(i,n),[i,+n]);fs.writeFileSync(`${out}/${String(i).padStart(2,'0')}.png`,Buffer.from(d.split(',')[1],'base64'))}
await b.close();srv.close();
