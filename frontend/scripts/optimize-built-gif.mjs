// Repack image-data sub-blocks only; preserve LZW bytes, all metadata,
// palettes, frame descriptors, disposal, transparency, delays and loop count.
import {readdir,readFile,writeFile} from "node:fs/promises";
import {join,resolve} from "node:path";
import {fileURLToPath} from "node:url";

export function optimizeGif(input){
 if(!Buffer.isBuffer(input)||input.length<14||input.length>8*1024*1024||!["GIF87a","GIF89a"].includes(input.toString("ascii",0,6)))return input;
 try{
  let pos=13,frames=0;
  const requireBytes=n=>{if(pos+n>input.length)throw Error("Truncated GIF");};
  if(input[10]&128)pos+=3*(1<<((input[10]&7)+1));
  requireBytes(0);
  if(!input.readUInt16LE(6)||!input.readUInt16LE(8))return input;
  const parts=[input.subarray(0,pos)];
  function subblocks(){
   const blocks=[];
   for(;;){
    requireBytes(1);const size=input[pos++];
    if(!size)return Buffer.concat(blocks);
    requireBytes(size);blocks.push(input.subarray(pos,pos+size));pos+=size;
   }
  }
  while(pos<input.length){
   const start=pos,marker=input[pos++];
   if(marker===0x3b){
    if(pos!==input.length||!frames)return input;
    parts.push(input.subarray(start,pos));
    const result=Buffer.concat(parts);
    return result.length<input.length?result:input;
   }
   if(marker===0x21){
    // All extension bytes (including extension block boundaries) stay intact.
    requireBytes(1);pos++;subblocks();parts.push(input.subarray(start,pos));continue;
   }
   if(marker!==0x2c)return input;
   requireBytes(9);
   const width=input.readUInt16LE(pos+4),height=input.readUInt16LE(pos+6),flags=input[pos+8];
   if(!width||!height)return input;
   pos+=9;
   if(flags&128)pos+=3*(1<<((flags&7)+1));
   requireBytes(1);const depth=input[pos++];
   if(depth<2||depth>8)return input;
   parts.push(input.subarray(start,pos));
   const compressed=subblocks();
   if(!compressed.length)return input;
   for(let at=0;at<compressed.length;at+=255){
    const block=compressed.subarray(at,at+255);
    parts.push(Buffer.from([block.length]),block);
   }
   parts.push(Buffer.from([0]));frames++;
  }
 }catch{}
 return input;
}

export async function optimizeBuiltGifs(root){
 let count=0,changed=0,before=0,after=0;
 async function walk(dir){
  for(const item of await readdir(dir,{withFileTypes:true})){
   const path=join(dir,item.name);
   if(item.isDirectory())await walk(path);
   else if(item.isFile()&&item.name.toLowerCase().endsWith(".gif")){
    const original=await readFile(path),optimized=optimizeGif(original);
    count++;before+=original.length;after+=optimized.length;
    if(optimized!==original){await writeFile(path,optimized);changed++;}
   }
  }
 }
 await walk(root);return {count,changed,before,after,savedBytes:before-after};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 console.log("Lossless GIF block optimization:",await optimizeBuiltGifs(fileURLToPath(new URL("../dist/images/",import.meta.url))));
}
