import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/story_game_progress.ts"),{loader:"ts",format:"esm"});
const {advanceAnsweredRound}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("rapid duplicate navigation cannot skip a challenge",()=>{
 let current=0;
 current=advanceAnsweredRound(current,0,5,true);
 current=advanceAnsweredRound(current,0,5,true);
 assert.equal(current,1);
});
test("unsolved and stale events do not move the challenge",()=>{
 assert.equal(advanceAnsweredRound(2,2,5,false),2);
 assert.equal(advanceAnsweredRound(2,1,5,true),2);
 assert.equal(advanceAnsweredRound(2,3,5,true),2);
});
test("last solved question ends the game exactly once",()=>{
 const end=advanceAnsweredRound(4,4,5,true);
 assert.equal(end,5);
 assert.equal(advanceAnsweredRound(end,4,5,true),5);
 assert.equal(advanceAnsweredRound(end,end,5,true),5);
});
test("invalid progress cannot advance",()=>{
 for(const [current,expected,total] of [[-1,-1,5],[1.5,1.5,5],[0,0,0],[0,0,Infinity],[0,0,2.5]])
  assert.equal(advanceAnsweredRound(current,expected,total,true),current);
});
test("both quiz views use guarded navigation and localized finish text",()=>{
 for(const [file,total] of [["StoryMiniGames","total"],["StoryHeroGame","rounds.length"]]){
  const source=read("../src/"+file+".tsx");
  assert.ok(source.includes("advanceAnsweredRound(i,index,"+total+",solved)"));
  assert.ok(source.includes("index==="+total+"-1?t.finish:t.next"));
  assert.ok(source.includes('finish:"Завершить"'));
  assert.ok(source.includes('finish:"Yakunlaş"'));
  assert.ok(source.includes('finish:"Finish"'));
 }
});
