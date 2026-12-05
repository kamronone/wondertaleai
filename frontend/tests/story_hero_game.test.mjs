import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync,existsSync} from "node:fs";
import {transformSync} from "esbuild";
const {code}=transformSync(readFileSync(new URL("../src/story_hero_game.ts",import.meta.url),"utf8"),{loader:"ts",format:"esm"});
const {heroRounds,HERO_IDS,HEROES}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("four distinct heroes, three unique choices and exactly one correct answer",()=>{
 for(const random of [()=>0,()=>.5,()=>.999]){
  const rounds=heroRounds(random);
  assert.deepEqual(rounds.map(r=>r.answer).sort(),[...HERO_IDS].sort());
  for(const r of rounds){
   assert.equal(r.choices.length,3);
   assert.equal(new Set(r.choices).size,3);
   assert.equal(r.choices.filter(id=>id===r.answer).length,1);
  }
 }
});
test("each hero has real public artwork and complete translations",()=>{
 for(const id of HERO_IDS){
  assert.ok(existsSync(new URL("../public/images/classics/"+id+"/pages/page-1.png",import.meta.url)));
  for(const field of ["name","clue","hint"])for(const lang of ["ru","uz","en"])assert.ok(HEROES[id][field][lang].trim());
 }
});
test("hero game is integrated and does not use private data or storage",()=>{
 const main=readFileSync(new URL("../src/StoryMiniGames.tsx",import.meta.url),"utf8");
 const ui=readFileSync(new URL("../src/StoryHeroGame.tsx",import.meta.url),"utf8");
 assert.match(main,/mode==="hero"\?<StoryHeroGame lang=\{lang\}/);
 assert.doesNotMatch(ui,/fetch\(|localStorage|sessionStorage|indexedDB/);
});
