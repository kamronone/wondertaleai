// Lossless recompression of public, static PNGs in dist only.
// Preserve every non-IDAT chunk and the exact inflated filtered pixel stream.
import {deflateSync,inflateSync,constants} from "node:zlib";
import {readdir,readFile,writeFile} from "node:fs/promises";
import {join,resolve} from "node:path";
import {fileURLToPath} from "node:url";
const signature=Buffer.from([137,80,78,71,13,10,26,10]);
const table=Uint32Array.from({length:256},(_,i)=>{
 let c=i;for(let j=0;j<8;j++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0;
});
function crc(data){
 let c=0xffffffff;
 for(const byte of data)c=table[(c^byte)&255]^(c>>>8);
 return (c^0xffffffff)>>>0;
}
export function pngChunk(type,data){
 const out=Buffer.alloc(data.length+12);
 out.writeUInt32BE(data.length,0);out.write(type,4,4,"ascii");data.copy(out,8);
 out.writeUInt32BE(crc(out.subarray(4,out.length-4)),out.length-4);return out;
}
export function optimizePng(input){
 if(!Buffer.isBuffer(input)||input.length>8*1024*1024||!input.subarray(0,8).equals(signature))return input;
 try{
  const chunks=[];let offset=8,ended=false;
  while(offset+12<=input.length){
   const length=input.readUInt32BE(offset),end=offset+12+length;
   if(end>input.length)return input;
   const raw=input.subarray(offset,end),type=raw.toString("ascii",4,8);
   if(crc(raw.subarray(4,-4))!==raw.readUInt32BE(raw.length-4))return input;
   chunks.push({type,raw,data:raw.subarray(8,-4)});offset=end;
   if(type==="IEND"){ended=true;break;}
  }
  if(!ended||offset!==input.length||chunks[0]?.type!=="IHDR"||chunks.some(c=>["acTL","fcTL","fdAT"].includes(c.type)))return input;
  const first=chunks.findIndex(c=>c.type==="IDAT");
  const last=chunks.findLastIndex(c=>c.type==="IDAT");
  if(first<0||chunks.slice(first,last+1).some(c=>c.type!=="IDAT"))return input;
  const pixels=inflateSync(Buffer.concat(chunks.slice(first,last+1).map(c=>c.data)),{maxOutputLength:32*1024*1024});
  // Try bounded alternative DEFLATE strategies on the same filtered bytes.
  // Do not change filters, color depth, palette, metadata or decoded pixels.
  let packed=deflateSync(pixels,{level:9});
  for(const strategy of [constants.Z_FILTERED,constants.Z_RLE]){
   const candidate=deflateSync(pixels,{level:9,strategy});
   if(candidate.length<packed.length)packed=candidate;
  }
  if(!inflateSync(packed,{maxOutputLength:32*1024*1024}).equals(pixels))return input;
  const output=Buffer.concat([signature,...chunks.slice(0,first).map(c=>c.raw),pngChunk("IDAT",packed),...chunks.slice(last+1).map(c=>c.raw)]);
  return output.length<input.length?output:input;
 }catch{return input;}
}
export async function optimizeBuiltImages(root){
 let count=0,before=0,after=0,changed=0;
 async function walk(dir){
  for(const item of await readdir(dir,{withFileTypes:true})){
   const path=join(dir,item.name);
   if(item.isDirectory())await walk(path);
   else if(item.isFile()&&item.name.toLowerCase().endsWith(".png")){
    const original=await readFile(path),optimized=optimizePng(original);
    count++;before+=original.length;after+=optimized.length;
    if(optimized!==original){await writeFile(path,optimized);changed++;}
   }
  }
 }
 await walk(root);return {count,changed,before,after,savedBytes:before-after};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 console.log("Lossless built PNG optimization:",await optimizeBuiltImages(fileURLToPath(new URL("../dist/images/",import.meta.url))));
}
