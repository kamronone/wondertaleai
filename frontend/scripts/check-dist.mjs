// Verify the exact built frontend files that can be published by Netlify.
import {existsSync,readdirSync,readFileSync,statSync} from "node:fs";
import {gzipSync} from "node:zlib";
import {resolve,join} from "node:path";
import {fileURLToPath} from "node:url";
import {dirname} from "node:path";

const root=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const dist=resolve(root,"dist");
const failures=[];
const need=(relative)=> {
 const path=resolve(dist,relative);
 if(!path.startsWith(dist+"/")||!existsSync(path)||!statSync(path).isFile()||statSync(path).size===0) {
  failures.push("Missing or empty: "+relative);
  return null;
 }
 return path;
};
const index=need("index.html");
if(index){
 const html=readFileSync(index,"utf8");
 if(!html.includes('<div id="root"')&&!html.includes('id="root"')) failures.push("Built entry has no React root");
 if(!html.includes("/assets/"))failures.push("Built entry does not reference bundled assets");
}
const assets=resolve(dist,"assets");
const bundles=existsSync(assets)?readdirSync(assets):[];
if(!bundles.some(name=>name.endsWith(".js")))failures.push("No compiled JavaScript");
if(!bundles.some(name=>name.endsWith(".css")))failures.push("No compiled CSS");
const gifs=["snow-white-wave","duckling-flutter","bremen-music"];
for(const name of gifs){
 const path=need("images/interactions/reactions/"+name+".gif");
 if(path&&readFileSync(path).toString("ascii",0,6)!=="GIF89a")failures.push("Invalid GIF: "+name);
}
for(let page=1;page<=8;page++){
 const path=need("images/classics/rapunzel/pages/page-"+page+".png");
 if(path&&!readFileSync(path).subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))
  failures.push("Invalid page PNG: "+page);
}
// Validate actual PNG headers and dimensions in the published build.
const installIcons=[["apple-touch-icon.png",180],["icon-192.png",192],["icon-512.png",512],["icon-maskable-512.png",512]];
for(const [name,size] of installIcons){
 const path=need("icons/"+name);
 if(!path)continue;
 const bytes=readFileSync(path);
 if(bytes.length<33||!bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))||bytes.toString("ascii",12,16)!=="IHDR"||bytes.readUInt32BE(16)!==size||bytes.readUInt32BE(20)!==size) failures.push("Invalid install icon: "+name);
}
need("manifest.webmanifest");
// Baseline: 908 kB entry JS and 411 kB CSS before framework splitting.
 // Guard total initial bytes, not merely individual chunk sizes.
 const initial=new Set();
 if(index){
  const html=readFileSync(index,"utf8");
  for(const match of html.matchAll(/<(?:script|link)\b[^>]*\b(?:src|href)=["'](\/assets\/[a-zA-Z0-9._/-]+\.(?:js|css))["'][^>]*>/gi))initial.add(match[1].slice(1));
 }
 const measure=(paths)=>paths.reduce((out,name)=>{
  const path=need(name);
  if(path){const bytes=readFileSync(path);out.rawBytes+=bytes.length;out.gzipBytes+=gzipSync(bytes).length;}
  return out;
 },{rawBytes:0,gzipBytes:0});
 const initialJS=measure([...initial].filter(name=>name.endsWith(".js")));
 const initialCSS=measure([...initial].filter(name=>name.endsWith(".css")));
 const allJS=measure(bundles.filter(name=>name.endsWith(".js")).map(name=>"assets/"+name));
 if(!initialJS.rawBytes||initialJS.gzipBytes>330000||initialJS.rawBytes>1000000)failures.push("Initial JS budget exceeded or missing");
 if(!initialCSS.rawBytes||initialCSS.gzipBytes>75000||initialCSS.rawBytes>450000)failures.push("Initial CSS budget exceeded or missing");
 if(allJS.gzipBytes>420000)failures.push("Total JS budget exceeded");
 const output={
 source:"frontend/dist",
 initialJS,initialCSS,allJS,
 javascript:bundles.filter(name=>name.endsWith(".js")).length,
 css:bundles.filter(name=>name.endsWith(".css")).length,
 reactionGifs:gifs.length,
 rapunzelPngPages:8,
 errors:failures,
};
console.log(JSON.stringify(output,null,2));
if(failures.length)process.exitCode=1;
