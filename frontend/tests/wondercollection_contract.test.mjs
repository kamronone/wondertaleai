import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/wondercollection_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {parseCollection,cardIds}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("validates collection progress and fixed catalog",()=>{
 const data={total:6,unlocked:0,cards:cardIds.map((id,i)=>({id,required:[1,5,10,1,1,15][i],progress:0,unlocked:false}))};
 assert.deepEqual(parseCollection(data),data);
 assert.equal(parseCollection({...data,unlocked:6}),null);
 assert.equal(parseCollection({...data,cards:data.cards.map((x,i)=>i===0?{...x,unlocked:true}:x)}),null);
});
