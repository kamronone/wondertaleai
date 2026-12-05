import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/telegram_native_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {supported,safeCall,shareUrl,bindNativeButton,applyNativeColors}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("native SDK support is defensive",()=>{
 assert.equal(supported(null,"8.0"),false);
 assert.equal(supported({initData:"signed",isVersionAtLeast:()=>{throw Error()}},"8.0"),false);
 assert.equal(safeCall(()=>{throw Error()}),false);
});
test("only curated Telegram invite URLs are shareable",()=>{
 const link="https://t.me/WonderTestBot?startapp=q_"+"a".repeat(32);
 assert.equal(new URL(shareUrl(link,"Hi")).searchParams.get("url"),link);
 assert.equal(shareUrl(link.replace("t.me","evil.example"),"Hi"),null);
 assert.equal(shareUrl(link+"&private=1","Hi"),null);
});
test("native button cleanup and legacy colors",()=>{
 const calls=[];const fn=()=>{};
 const cleanup=bindNativeButton({show:()=>calls.push("show"),hide:()=>calls.push("hide"),onClick:f=>assert.equal(f,fn),offClick:f=>assert.equal(f,fn)},true,fn);
 cleanup();assert.deepEqual(calls,["show","hide"]);
 const colors=[];applyNativeColors({initData:"signed",isVersionAtLeast:v=>v==="6.1",setHeaderColor:v=>colors.push(v)},"night");
 assert.deepEqual(colors,["bg_color"]);
});
