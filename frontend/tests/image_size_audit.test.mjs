import test from "node:test";
import assert from "node:assert/strict";
import {mkdtemp,mkdir,writeFile,rm,symlink} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {auditImages} from "../scripts/audit-image-sizes.mjs";

test("inventory reports exact duplicates and format totals, without changing files",async()=>{
 const root=await mkdtemp(join(tmpdir(),"wt-assets-"));
 try{
  await mkdir(join(root,"legacy"));
  await writeFile(join(root,"a.png"),"same");
  await writeFile(join(root,"legacy","a.png"),"same");
  await writeFile(join(root,"b.gif"),"other");
  await writeFile(join(root,"ignore.svg"),"ignored");
  const result=await auditImages(root);
  assert.equal(result.count,3);assert.equal(result.totalBytes,13);
  assert.equal(result.duplicateBytes,4);
  assert.deepEqual(result.byFormat,{gif:{count:1,bytes:5},png:{count:2,bytes:8}});
  assert.deepEqual(result.duplicates[0].paths,["a.png","legacy/a.png"]);
  assert.deepEqual(await auditImages(root),result);
 }finally{await rm(root,{recursive:true,force:true});}
});
test("inventory flags large assets and skips symbolic links",async()=>{
 const root=await mkdtemp(join(tmpdir(),"wt-assets-"));
 try{
  await writeFile(join(root,"large.PNG"),Buffer.alloc(1000001));
  await writeFile(join(root,"large.gif"),Buffer.alloc(500001));
  await symlink(join(root,"large.PNG"),join(root,"alias.png"));
  const result=await auditImages(root);
  assert.equal(result.count,2);assert.equal(result.largePng.length,1);assert.equal(result.largeGif.length,1);
  assert.equal(result.duplicateBytes,0);
 }finally{await rm(root,{recursive:true,force:true});}
});
