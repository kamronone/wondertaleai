import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import ts from "typescript";
const src=readFileSync(new URL("../src/telegram_account.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {readTelegramLinkState,telegramAuthPayload}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("rejects inconsistent link state",()=>{
 for(const value of [null,{}, {linked:false,active:true},{linked:"true",active:true}])assert.equal(readTelegramLinkState(value),null);
 assert.deepEqual(readTelegramLinkState({linked:true,active:false}),{linked:true,active:false});
});
test("payload never sends a password for Telegram login or initData for unlink",()=>{
 assert.deepEqual(telegramAuthPayload("login","signed-data","not-used"),{init_data:"signed-data"});
 assert.deepEqual(telegramAuthPayload("unlink","not-used","secure123456"),{password:"secure123456"});
 assert.deepEqual(telegramAuthPayload("link","signed-data","secure123456"),{init_data:"signed-data",password:"secure123456"});
 assert.throws(()=>telegramAuthPayload("login",null,""));
 assert.throws(()=>telegramAuthPayload("link","signed-data","short"));
});
test("explicit opt-in and memory-only credentials",()=>{
 const parent=readFileSync(new URL("../src/ParentAccount.tsx",import.meta.url),"utf8");
 const panel=readFileSync(new URL("../src/TelegramAccountPanel.tsx",import.meta.url),"utf8");
 assert.match(parent,/VITE_ENABLE_TELEGRAM==="true"/);
 assert.match(panel,/setAdult\(false\)/);
 assert.match(panel,/onLogin\(data\.access_token\)/);
 assert.doesNotMatch(src+panel,/localStorage|sessionStorage|initDataUnsafe|console\.log/);
});
