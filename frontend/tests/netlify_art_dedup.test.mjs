import test from "node:test";
import assert from "node:assert/strict";
import {mkdtemp,mkdir,writeFile,readFile,rm,access} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {deduplicateRedHood} from "../scripts/deduplicate-netlify-art.mjs";
async function fixture(run){
 const dir=await mkdtemp(join(tmpdir(),"wt-dedup-"));
 const root=join(dir,"images","classics","red-hood");
 try{
  for(const folder of ["pages","watercolor"]){
   await mkdir(join(root,folder),{recursive:true});
   for(let i=1;i<=8;i++)await writeFile(join(root,folder,"page-"+i+".png"),Buffer.from([137,80,78,71,13,10,26,10,i]));
  }
  await run(dir,root);
 }finally{await rm(dir,{recursive:true,force:true});}
}
test("only verified duplicate copies are removed",()=>fixture(async(dir,root)=>{
 assert.deepEqual(await deduplicateRedHood(dir),{removed:8,bytes:72});
 for(let i=1;i<=8;i++){
  assert.equal((await readFile(join(root,"pages","page-"+i+".png")))[8],i);
  await assert.rejects(access(join(root,"watercolor","page-"+i+".png")));
 }
}));
test("a mismatch aborts before any alias is deleted",()=>fixture(async(dir,root)=>{
 await writeFile(join(root,"watercolor","page-8.png"),Buffer.from([137,80,78,71,13,10,26,10,99]));
 await assert.rejects(deduplicateRedHood(dir),/Unverified artwork duplicate/);
 for(let i=1;i<=8;i++)await access(join(root,"watercolor","page-"+i+".png"));
}));
test("missing files abort before any alias is deleted",()=>fixture(async(dir,root)=>{
 await rm(join(root,"watercolor","page-8.png"));
 await assert.rejects(deduplicateRedHood(dir));
 for(let i=1;i<=7;i++)await access(join(root,"watercolor","page-"+i+".png"));
}));
