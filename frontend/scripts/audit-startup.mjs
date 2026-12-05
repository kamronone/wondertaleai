// Measure emitted startup files, never inspect user data or call external services.
import {readFileSync,readdirSync,statSync,existsSync} from "node:fs";
import {resolve,join} from "node:path";
import {fileURLToPath} from "node:url";
import {gzipSync} from "node:zlib";
const dist=fileURLToPath(new URL("../dist/",import.meta.url));
const index=readFileSync(join(dist,"index.html"),"utf8");
const initial=[...new Set([...index.matchAll(/<(?:script|link)\b[^>]*\b(?:src|href)=["'](\/assets\/[a-zA-Z0-9._-]+\.(?:js|css))["']/gi)].map(m=>m[1]))];
const assets=readdirSync(join(dist,"assets")).filter(n=>/\.(js|css)$/.test(n)).map(n=>"/assets/"+n);
function measure(names){
 return names.reduce((total,name)=>{
  const data=readFileSync(resolve(dist,name.slice(1)));
  total.raw+=data.length;total.gzip+=gzipSync(data).length;return total;
 },{raw:0,gzip:0});
}
const publicArt=["images/wondertale-hero.webp","images/wondertale-welcome.png","images/library-magic-castle.png","images/create-dragon.png"].map(path=>({path,bytes:existsSync(join(dist,path))?statSync(join(dist,path)).size:null}));
const report={initialJS:measure(initial.filter(x=>x.endsWith(".js"))),initialCSS:measure(initial.filter(x=>x.endsWith(".css"))),deferredJS:measure(assets.filter(x=>x.endsWith(".js")&&!initial.includes(x))),initialAssets:initial,publicArt};
console.log(JSON.stringify(report,null,2));
if(!report.initialJS.raw||!report.initialCSS.raw)process.exitCode=1;
