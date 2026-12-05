// Stamp the emitted worker with a deterministic hash of the complete build.
// Run after Vite, before publishing dist. No network, no source mutations.
import {createHash} from "node:crypto";
import {createReadStream} from "node:fs";
import {readFile,readdir,writeFile,stat} from "node:fs/promises";
import {join,relative,resolve} from "node:path";
import {fileURLToPath} from "node:url";

const marker=/^const CACHE = "(wondertale-public-v\d+)(?:-[a-f0-9]{64})?";$/gm;
export async function stampWorker(dist){
 const worker=join(dist,"sw.js");
 const source=await readFile(worker,"utf8");
 const matches=[...source.matchAll(marker)];
 if(matches.length!==1)throw Error("Expected exactly one service worker cache marker");
 const canonical=source.replace(marker,(_,base)=>`const CACHE = "${base}";`);
 const files=[];
 async function walk(directory){
  for(const entry of await readdir(directory,{withFileTypes:true})){
   const path=join(directory,entry.name);
   if(entry.isDirectory())await walk(path);
   else if(entry.isFile())files.push(path);
   else throw Error("Unexpected non-file in build: "+path);
  }
 }
 await walk(dist);
 if(!files.includes(join(dist,"index.html")))throw Error("Missing built HTML");
 const hash=createHash("sha256");
 for(const path of files.sort()){
  const name=relative(dist,path).split("\\").join("/");
  const size=path===worker?Buffer.byteLength(canonical):(await stat(path)).size;
  hash.update(JSON.stringify([name,size])+"\n");
  if(path===worker)hash.update(canonical);
  else for await(const chunk of createReadStream(path))hash.update(chunk);
 }
 const cache=matches[0][1]+"-"+hash.digest("hex");
 const stamped=canonical.replace(marker,()=>`const CACHE = "${cache}";`);
 await writeFile(worker,stamped,"utf8");
 return cache;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 console.log("PWA build cache:",await stampWorker(fileURLToPath(new URL("../dist/",import.meta.url))));
}
