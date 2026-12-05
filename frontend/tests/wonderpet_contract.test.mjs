import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/wonderpet_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {parsePet}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("validates earned milestones and equipped accessories",()=>{
 const pet={xp:5,level:2,counts:{feed:5,pet:0,play:0},accessory:"scarf",accessories:["none","scarf","crown","star"].map((id,i)=>({id,required_xp:i*5,unlocked:i<=1}))};
 assert.deepEqual(parsePet(pet),pet);
 assert.equal(parsePet({...pet,accessory:"crown"}),null);
 assert.equal(parsePet({...pet,xp:6}),null);
 assert.equal(parsePet({...pet,counts:{feed:6,pet:0,play:0}}),null);
});
