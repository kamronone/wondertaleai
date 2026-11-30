import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/story_mini_games.ts"),{loader:"ts",format:"esm"});
const {wordRounds,orderRounds}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("word questions have exactly one real answer and distinct alternatives",()=>{
 const pages=[{text:"Rainbow pencils and magical journeys through forests."},{text:"The dragon watches sunshine."}];
 const rounds=wordRounds(pages,"en");
 assert.equal(rounds.length,5);
 for(const r of rounds){
  assert.equal(new Set(r.choices).size,3);
  assert.equal(r.choices.filter(c=>pages.some(p=>p.text.toLowerCase().split(/[^a-z]+/).includes(c))).length,1);
  assert.ok(r.choices.includes(r.answer));
 }
 assert.deepEqual(wordRounds([{text:"a an the"}],"en"),[]);
});
test("ordering uses distinct real excerpts in actual page order",()=>{
 const rounds=orderRounds([{text:"First event in the forest"},{text:"Second event beside the river"},{text:"Same duplicate excerpt"},{text:"Same duplicate excerpt"},{text:"Later event near the castle"},{text:"Final event in the village"}]);
 assert.deepEqual(rounds,[{first:"First event in the forest",second:"Second event beside the river"},{first:"Later event near the castle",second:"Final event in the village"}]);
});
test("games respect device preferences, focus and bedtime",()=>{
 assert.match(read("../src/main.tsx"),/page===active.pages.length-1&&familyReadingPreferences.extraActivities&&!readerFocusMode&&!readerNightMode&&bedtimeUntil===null/);
 assert.doesNotMatch(read("../src/StoryMiniGames.tsx"),/fetch\(|localStorage|sessionStorage|indexedDB/);
});


test("word challenges sample the whole story including its ending",()=>{
 const pages=["rabbit garden","forest meadow","lantern bridge","castle tower","silver clouds","gentle winds","turtle valley","victory sunrise"].map(text=>({text}));
 const rounds=wordRounds(pages,"en");
 assert.equal(rounds.length,5);
 assert.ok(rounds.some(r=>r.answer==="victory"||r.answer==="sunrise"));
 assert.ok(rounds.some(r=>r.answer==="rabbit"||r.answer==="garden"));
 assert.equal(new Set(rounds.map(r=>r.answer)).size,5);
});
test("Uzbek spelling variants cannot appear as misleading distractors",()=>{
 const rounds=wordRounds([{text:"Quyosh kamalak sarguzasht va qorparça haqida ertak."}],"uz");
 assert.ok(rounds.length>0);
 for(const r of rounds){
  for(const option of r.choices.filter(c=>c!==r.answer)){
   assert.ok(!["quyoş","sarguzaşt","kamalak","qorparça"].includes(option));
  }
 }
});
test("equivalent spellings are not counted as separate correct answers",()=>{
 const rounds=wordRounds([{text:"quyosh quyoş sarguzasht sarguzaşt"}],"uz");
 assert.equal(rounds.length,2);
});
test("short chapters can be supplemented by other chapters",()=>{
 const rounds=wordRounds([{text:"A fox."},{text:"rabbit meadow castle lantern garden"},{text:"The end."}],"en");
 assert.equal(rounds.length,5);
});
