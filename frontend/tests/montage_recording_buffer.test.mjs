import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transform} from "esbuild";
const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
const {code}=await transform(read("../src/montage_recording_buffer.ts"),{loader:"ts",format:"esm",target:"es2022"});
const {createMontageBuffer,MAX_MONTAGE_BYTES}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("complete recording accepts final data after intentional stop",async()=>{
 const buffer=createMontageBuffer(8);
 buffer.append(new Blob(["abc"]));buffer.allowFinish();buffer.append(new Blob(["def"]));
 assert.equal(await buffer.finish("video/mp4").text(),"abcdef");
 assert.throws(()=>buffer.finish("video/mp4"),/Incomplete/);
});
test("premature stop never returns partial film",()=>{
 const buffer=createMontageBuffer(8);buffer.append(new Blob(["abc"]));
 assert.throws(()=>buffer.finish("video/webm"),/Incomplete/);
 assert.throws(()=>buffer.allowFinish(),/closed/);
});
test("overflow is terminal and cannot return a partial recording",()=>{
 const buffer=createMontageBuffer(4);buffer.append(new Blob(["abc"]));
 assert.throws(()=>buffer.append(new Blob(["de"])),/size exceeded/);
 assert.throws(()=>buffer.allowFinish(),/closed/);
});
test("empty or invalid media cannot be exported",()=>{
 for(const mime of ["video/webm","text/html"]){
  const buffer=createMontageBuffer(8);
  if(mime==="text/html")buffer.append(new Blob(["abc"]));
  buffer.allowFinish();assert.throws(()=>buffer.finish(mime),/Incomplete/);
 }
});
test("discarded recording cannot be reused",()=>{
 const buffer=createMontageBuffer();buffer.discard();
 assert.throws(()=>buffer.append(new Blob(["x"])),/closed/);
 assert.equal(MAX_MONTAGE_BYTES,64*1024*1024);
});
test("studio explicitly permits completion only after all scenes",()=>{
 const studio=read("../src/CartoonStudio.tsx");
 assert.match(studio,/if\(active.state!=="recording"\)throw new Error\("Recording stopped early"\)/);
 assert.match(studio,/if\(signal\.aborted\|\|document\.hidden\|\|active\.state!=="recording"\)throw new Error\("Cancelled"\);\s*recordingBuffer\.allowFinish\(\);\s*active\.stop\(\)/);
 assert.match(studio,/recordingBuffer\.finish\(active\.mimeType\|\|mime\)/);
 assert.match(studio,/if\(recordingError\|\|signal.aborted\)return/);
});
