import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const source=readFileSync(new URL("../src/story_puzzle.ts",import.meta.url),"utf8");
const {code}=transformSync(source,{loader:"ts",format:"esm"});
const {createPuzzle,solvedPuzzle,selectPuzzleTile,puzzleTilePosition}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("valid shuffled board is never initially solved",()=>{
 for(const size of [2,3]){
  for(const random of [()=>0,()=>.3,()=>.999]){
   const state=createPuzzle(size,random);
   assert.deepEqual([...state.tiles].sort((a,b)=>a-b),Array.from({length:size*size},(_,i)=>i));
   assert.equal(solvedPuzzle(state),false);
  }
 }
 assert.throws(()=>createPuzzle(4));
});
test("all permutations can be solved by swapping two pieces",()=>{
 for(const size of [2,3]){
  let state=createPuzzle(size,()=>.3);
  for(let index=0;index<state.tiles.length;index++){
   if(state.tiles[index]===index)continue;
   const target=state.tiles.indexOf(index);
   state=selectPuzzleTile(selectPuzzleTile(state,index),target);
  }
  assert.ok(solvedPuzzle(state));
  assert.equal(selectPuzzleTile(state,0),state);
 }
});
test("repeat selection cancels without a move; invalid indexes ignored",()=>{
 const state=createPuzzle(2,()=>.3);
 assert.equal(selectPuzzleTile(state,-1),state);
 assert.equal(selectPuzzleTile(state,NaN),state);
 assert.deepEqual(selectPuzzleTile(selectPuzzleTile(state,1),1),state);
 assert.equal(puzzleTilePosition(8,3),"100% 100%");
 assert.equal(puzzleTilePosition(4,3),"50% 50%");
});

test("puzzle waits for a real image and supports retry after network failure",()=>{
 const component=readFileSync(new URL("../src/StoryPuzzleGame.tsx",import.meta.url),"utf8");
 assert.match(component,/available&&!imageReady&&<p role="status"/);
 assert.match(component,/imageReady\?<div className="puzzle-board"/);
 assert.match(component,/window\.clearTimeout\(timer\)/);
 assert.match(component,/12000/);
 assert.match(component,/key=\{art\+":"\+attempt\}/);
 assert.match(component,/onClick=\{retry\}/);
 assert.match(component,/hint&&imageReady/);
});
