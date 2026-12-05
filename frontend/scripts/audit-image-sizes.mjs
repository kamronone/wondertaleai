// Read-only inventory of bundled public raster artwork. No image mutations.
import {createHash} from "node:crypto";
import {createReadStream} from "node:fs";
import {readdir,stat} from "node:fs/promises";
import {join,relative,resolve,extname} from "node:path";
import {fileURLToPath} from "node:url";

const extensions=new Set([".png",".gif",".webp",".jpg",".jpeg"]);
export async function auditImages(root){
 const files=[];
 async function walk(directory){
  for(const entry of await readdir(directory,{withFileTypes:true})){
   const path=join(directory,entry.name);
   if(entry.isDirectory())await walk(path);
   else if(entry.isFile()&&extensions.has(extname(entry.name).toLowerCase())){
    const {size}=await stat(path);
    const hash=createHash("sha256");
    for await(const chunk of createReadStream(path))hash.update(chunk);
    files.push({path:relative(root,path).split("\\").join("/"),bytes:size,sha256:hash.digest("hex")});
   }
  }
 }
 await walk(root);
 files.sort((a,b)=>b.bytes-a.bytes||a.path.localeCompare(b.path));
 const groups=new Map();
 const byFormat={};
 for(const file of files){
  const format=extname(file.path).toLowerCase().slice(1);
  const totals=byFormat[format]??={count:0,bytes:0};
  totals.count++;totals.bytes+=file.bytes;
  const group=groups.get(file.sha256)??[];
  group.push(file);groups.set(file.sha256,group);
 }
 const duplicates=[...groups.values()].filter(group=>group.length>1).map(group=>({bytes:group[0].bytes,paths:group.map(file=>file.path)}));
 return {count:files.length,totalBytes:files.reduce((sum,file)=>sum+file.bytes,0),byFormat,duplicateBytes:duplicates.reduce((sum,group)=>sum+group.bytes*(group.paths.length-1),0),duplicates,largest:files.slice(0,20),largePng:files.filter(file=>/\.png$/i.test(file.path)&&file.bytes>1000000),largeGif:files.filter(file=>/\.gif$/i.test(file.path)&&file.bytes>500000)};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const root=fileURLToPath(new URL("../public/images/",import.meta.url));
 console.log(JSON.stringify(await auditImages(root),null,2));
}
