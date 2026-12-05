import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const compile=path=>ts.transpileModule(readFileSync(new URL(path,import.meta.url),"utf8"),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const url=s=>"data:text/javascript;base64,"+Buffer.from(s).toString("base64");
const dep=url(compile("../src/friend_quest_contract.ts"));
const {parseTask,parseTaskResult}=await import(url(compile("../src/wondertasks_contract.ts").replace('"./friend_quest_contract"',JSON.stringify(dep))));
test("task validates score, questions and badges",()=>{
 const v={day:739955,catalog_id:"three-pigs-v1",title:"Story",questions:[1,2,3].map(id=>({id,text:"Question",options:["a","b","c"]})),best:2,completed:true,attempts_remaining:2,badges:["three-pigs-v1","red-hood-v1","cinderella-v1","kolobok-v1"].map(id=>({id,title:id,earned:id==="three-pigs-v1"}))};
 assert.deepEqual(parseTask(v),v);
 assert.equal(parseTask({...v,completed:false}),null);
 assert.equal(parseTaskResult({score:3,task:v}),null);
});
