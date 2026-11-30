import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/personal_book_status.ts"),{loader:"ts",format:"esm"});
const {parseBookReadiness}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const valid={total_pages:8,counts:{not_requested:7,pending_review:0,needs_review:0,ready:1},pages:Array.from({length:8},(_,i)=>({page_number:i+1,status:i===0?"ready":"not_requested"})),generation_started:false};
test("readiness validates counts and page order",()=>{
 assert.equal(parseBookReadiness(valid).counts.ready,1);
 assert.throws(()=>parseBookReadiness({...valid,generation_started:true}));
 assert.throws(()=>parseBookReadiness({...valid,counts:{...valid.counts,ready:2}}));
 assert.throws(()=>parseBookReadiness({...valid,pages:[...valid.pages].reverse()}));
});
test("local interface does not upload photos or start generation",()=>{
 const s=read("../src/PersonalBookStatus.tsx");
 assert.match(s,/redirect:"error",credentials:"omit"/);
 assert.doesNotMatch(s,/type="file"|method:"POST"|localStorage|sessionStorage/);
 assert.match(read("../src/main.tsx"),/import.meta.env.DEV&&import.meta.env.VITE_ENABLE_PERSONAL_BOOK_STATUS==="true"/);
});


test("local readiness rejects changed book counts and non-origin URLs and times out",()=>{
 const s=read("../src/PersonalBookStatus.tsx");
 assert.match(s,/url\.pathname!=="\/"\|\|url\.search\|\|url\.hash/);
 assert.match(s,/v\.total_pages!==selectedPageCount/);
 assert.match(s,/\[api,session,book,selectedPageCount\]/);
 assert.match(s,/if\(request\.current===c\)\{c\.abort\(\);request\.current=null;setBusy\(false\);setError\(true\);\}/);
 assert.match(s,/window\.clearTimeout\(timer\)/);
});
