import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const {code}=transformSync(readFileSync(new URL("../src/cartoon_voice_settings.ts",import.meta.url),"utf8"),{loader:"ts",format:"esm"});
const {validCartoonRate,shouldAdvanceCartoon}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("finished speech cannot skip the minimum scene time",()=>{
 assert.equal(shouldAdvanceCartoon(2,8,false,.9),false);
 assert.equal(shouldAdvanceCartoon(8,8,false,.9),true);
 assert.equal(shouldAdvanceCartoon(8,8,true,.9),false);
 assert.equal(shouldAdvanceCartoon(30,8,true,.9),true);
});
test("watchdog adjusts to slow voices and invalid input",()=>{
 assert.equal(shouldAdvanceCartoon(40,20,true,.75),false);
 assert.equal(shouldAdvanceCartoon(54,20,true,.75),true);
 assert.equal(shouldAdvanceCartoon(NaN,8,false,1),false);
 assert.equal(validCartoonRate(2),.9);
 assert.equal(validCartoonRate(.75),.75);
});
