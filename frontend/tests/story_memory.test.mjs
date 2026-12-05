import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync,existsSync} from "node:fs";
import {transformSync} from "esbuild";
const source=readFileSync(new URL("../src/story_memory.ts",import.meta.url),"utf8");
const {code}=transformSync(source,{loader:"ts",format:"esm"});
const {createMemory,revealMemory,hideMemory,MEMORY_ART}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("each difficulty has exactly two of each picture and distinct ids",()=>{
 for(const count of [2,3,4]){
  const state=createMemory(count,()=>.3);
  assert.equal(state.cards.length,count*2);
  assert.equal(new Set(state.cards.map(c=>c.id)).size,count*2);
  for(const art of MEMORY_ART.slice(0,count))assert.equal(state.cards.filter(c=>c.art===art).length,2);
 }
 for(const art of MEMORY_ART)assert.ok(existsSync(new URL("../public/images/classics/"+art+"/pages/page-1.png",import.meta.url)));
});
test("same card cannot match itself, third reveal waits for dismissal",()=>{
 const start=createMemory(3,()=>.3);
 const a=revealMemory(start,0);
 assert.equal(revealMemory(a,0),a);
 const wrong=revealMemory(a,2);
 assert.deepEqual(wrong.open,[0,2]);
 assert.equal(revealMemory(wrong,1),wrong);
 assert.equal(wrong.moves,1);
 assert.deepEqual(hideMemory(wrong).open,[]);
});
test("matching cards stay revealed and can only score once",()=>{
 let state=createMemory(3,()=>.3);
 for(const id of [0,1,2,3,4,5])state=revealMemory(state,id);
 assert.equal(state.matched.length,6);
 assert.equal(state.moves,3);
 assert.equal(revealMemory(state,0),state);
 assert.throws(()=>createMemory(5),/Invalid pair count/);
});
