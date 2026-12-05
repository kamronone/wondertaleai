import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/wondergift_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {giftCode,safeGiftLink,parseGift}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("gift links cannot target arbitrary hosts or private IDs",()=>{
 const code="a".repeat(32),url="https://t.me/TestBot?startapp=g_"+code;
 assert.equal(giftCode("start_param=g_"+code),code);
 assert.equal(giftCode("start_param=q_"+code),null);
 assert.equal(safeGiftLink(url,code),url);
 assert.equal(safeGiftLink(url+"&other=1",code),null);
 assert.equal(safeGiftLink(url.replace("t.me","evil.example"),code),null);
 assert.ok(parseGift({code,kind:"dragon",expires_at:100,received:false,share_url:url}));
 assert.equal(parseGift({code,kind:"private-book",expires_at:100,received:false,share_url:url}),null);
});
