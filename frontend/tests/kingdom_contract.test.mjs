import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/kingdom_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {parseKingdom}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("checks wallet conservation and known inventory",()=>{
 const state={earned:10,balance:8,items:[{id:"garden",cost:2,unlocked:true},{id:"fountain",cost:3,unlocked:false},{id:"dragon",cost:5,unlocked:false}]};
 assert.deepEqual(parseKingdom(state),state);
 assert.equal(parseKingdom({...state,balance:9}),null);
 assert.equal(parseKingdom({...state,items:[state.items[0],state.items[0],state.items[2]]}),null);
});
