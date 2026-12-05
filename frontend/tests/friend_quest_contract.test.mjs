import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/friend_quest_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {questCode,launchQuestCode,shareLink,parseQuest,parseResult}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
const code="a".repeat(32);
test("only opaque quest routes and exact t.me share links",()=>{
 assert.equal(launchQuestCode("start_param=q_"+code),code);
 assert.equal(questCode("../private"),null);
 assert.equal(shareLink("https://t.me/ExampleBot?startapp=q_"+code,code),"https://t.me/ExampleBot?startapp=q_"+code);
 for(const url of ["https://evil.example/ExampleBot?startapp=q_"+code,"https://t.me/ExampleBot?startapp=q_"+code+"&x=y","https://t.me/ExampleBot?startapp=q_wrong"])assert.equal(shareLink(url,code),null);
});
test("validate score and prize contract",()=>{
 assert.ok(parseResult({score:10,total:10,stars:10,treasure_unlocked:true,attempts_remaining:4}));
 assert.equal(parseResult({score:9,total:10,stars:9,treasure_unlocked:true,attempts_remaining:4}),null);
 assert.equal(parseQuest({title:"Test",questions:[],attempts_remaining:5}),null);
});
