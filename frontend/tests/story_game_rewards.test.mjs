import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/story_game_rewards.ts"),{loader:"ts",format:"esm"});
const {availableGames,recordCompletion,gameRewards}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("only available games count, and each awards one star",()=>{
 const available=availableGames(5,0);
 assert.deepEqual(available,["word","memory","puzzle","hero"]);
 let completed=recordCompletion([],"word",available);
 assert.equal(recordCompletion(completed,"word",available),completed);
 assert.equal(recordCompletion(completed,"order",available),completed);
 assert.equal(recordCompletion(completed,"unknown",available),completed);
 assert.equal(gameRewards(completed,available).count,1);
 assert.equal(gameRewards(completed,available).total,4);
 for(const id of available)completed=recordCompletion(completed,id,available);
 assert.equal(gameRewards(completed,available).all,true);
 assert.equal(gameRewards(completed,available).count,4);
});
test("session rewards start empty and cannot leak across mounts",()=>{
 assert.equal(gameRewards([],availableGames(1,1)).count,0);
 assert.equal(gameRewards([],[]).all,false);
 assert.doesNotMatch(read("../src/StoryMiniGames.tsx"),/fetch\(|localStorage|sessionStorage|indexedDB/);
});
test("all five modes are connected to real completion events",()=>{
 const main=read("../src/StoryMiniGames.tsx");
 assert.match(main,/index===total-1\)markComplete\(mode\)/);
 for(const [file,id] of [["StoryMemoryGame","memory"],["StoryPuzzleGame","puzzle"],["StoryHeroGame","hero"]]){
  assert.ok(read("../src/"+file+".tsx").includes('onComplete("'+id+'")'));
  assert.ok(main.includes("<"+file+" lang={lang} onComplete={markComplete}"));
 }
 assert.match(read("../src/StoryPuzzleGame.tsx"),/if\(done&&imageReady\)onComplete/);
});
