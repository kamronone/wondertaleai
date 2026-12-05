import test from "node:test";
import assert from "node:assert/strict";
import {deflateSync,inflateSync,constants} from "node:zlib";
import {mkdtemp,writeFile,readFile,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {optimizePng,pngChunk,optimizeBuiltImages} from "../scripts/optimize-built-png.mjs";
const signature=Buffer.from([137,80,78,71,13,10,26,10]);
const header=Buffer.alloc(13);header.writeUInt32BE(32,0);header.writeUInt32BE(32,4);header[8]=8;header[9]=2;
const pixels=Buffer.alloc(32*(32*3+1),0);
const metadata=pngChunk("tEXt",Buffer.from("Comment\0Keep metadata"));
const data=deflateSync(pixels,{level:0});
const image=Buffer.concat([signature,pngChunk("IHDR",header),metadata,pngChunk("IDAT",data.subarray(0,8)),pngChunk("IDAT",data.subarray(8)),pngChunk("IEND",Buffer.alloc(0))]);
function decoded(bytes){
 let pos=8;const parts=[];
 while(pos<bytes.length){
  const n=bytes.readUInt32BE(pos);if(bytes.toString("ascii",pos+4,pos+8)==="IDAT")parts.push(bytes.subarray(pos+8,pos+8+n));pos+=n+12;
 }
 return inflateSync(Buffer.concat(parts));
}
test("lossless optimization preserves exact pixels, dimensions and metadata",()=>{
 const result=optimizePng(image);
 assert.ok(result.length<image.length);
 assert.deepEqual(decoded(result),pixels);
 assert.ok(result.includes(metadata));assert.ok(result.includes(pngChunk("IHDR",header)));
 assert.deepEqual(optimizePng(result),result);
});
test("invalid CRC, trailing bytes and animated PNG are left unchanged",()=>{
 const bad=Buffer.from(image);bad[bad.length-1]^=1;
 const animation=Buffer.concat([signature,pngChunk("IHDR",header),pngChunk("acTL",Buffer.alloc(8)),pngChunk("IDAT",data),pngChunk("IEND",Buffer.alloc(0))]);
 for(const item of [bad,Buffer.concat([image,Buffer.from("trailing")]),animation])assert.equal(optimizePng(item),item);
});
test("build optimizer reports real byte savings and leaves GIFs alone",async()=>{
 const dir=await mkdtemp(join(tmpdir(),"wt-lossless-"));
 try{
  await writeFile(join(dir,"page.png"),image);await writeFile(join(dir,"reaction.gif"),"GIF89a");
  const result=await optimizeBuiltImages(dir);
  assert.equal(result.count,1);assert.equal(result.changed,1);assert.ok(result.savedBytes>0);
  assert.deepEqual(decoded(await readFile(join(dir,"page.png"))),pixels);
  assert.equal(await readFile(join(dir,"reaction.gif"),"utf8"),"GIF89a");
 }finally{await rm(dir,{recursive:true,force:true});}
});


test("alternative compression strategies never enlarge the image or alter the filtered stream",()=>{
 const samples=[Buffer.alloc(pixels.length,0),Buffer.from(pixels.map((_,i)=>i%251)),Buffer.from(pixels.map((_,i)=>Math.floor(i/31)%256))];
 for(const sample of samples){
  // Keep each row's PNG filter byte valid.
  for(let row=0;row<32;row++)sample[row*97]=0;
  const compressed=deflateSync(sample,{level:9});
  const original=Buffer.concat([signature,pngChunk("IHDR",header),metadata,pngChunk("IDAT",compressed),pngChunk("IEND",Buffer.alloc(0))]);
  const result=optimizePng(original);
  const best=Math.min(...[constants.Z_DEFAULT_STRATEGY,constants.Z_FILTERED,constants.Z_RLE].map(strategy=>deflateSync(sample,{level:9,strategy}).length));
  assert.equal(result.length,original.length-compressed.length+best);
  assert.ok(result.length<=original.length);
  assert.deepEqual(decoded(result),sample);
  assert.ok(result.includes(metadata));
  assert.deepEqual(optimizePng(result),result);
 }
});
