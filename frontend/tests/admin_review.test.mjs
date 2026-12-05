import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/admin_review.ts"),{loader:"ts",format:"esm"});
const {parseReviewPage}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const id="11111111-1111-4111-8111-111111111111";
const row={id,created_at:"2026-11-29T00:00:00Z",completed_at:null,status:"needs_review"};
const valid=()=>({kind:"text",scope:"operational_review",approval_enabled:false,items:[row],next_cursor:null});
test("review response exposes only bounded metadata",()=>{
 const value=valid();value.items=[{...row,payload:"private"}];
 assert.deepEqual(parseReviewPage(value,"text",null),{items:[row],next_cursor:null});
});
test("review rejects mismatched kind, approvals, duplicate rows and invalid cursor",()=>{
 for(const v of [{...valid(),kind:"illustrations"},{...valid(),approval_enabled:true},{...valid(),items:[row,row]},{...valid(),next_cursor:id},{...valid(),items:[{...row,status:"completed"}]}])assert.throws(()=>parseReviewPage(v,"text",null));
 assert.throws(()=>parseReviewPage(valid(),"text",id));
});
test("review is authenticated, read-only and opt-in",()=>{
 const s=read("../src/AdminReviewPanel.tsx");
 assert.match(s,/Authorization:"Bearer "\+session/);
 assert.match(s,/cache:"no-store"/);
 assert.doesNotMatch(s,/method:"POST"|localStorage|sessionStorage/);
 assert.match(read("../src/AdminOverviewPanel.tsx"),/VITE_ENABLE_ADMIN_REVIEW==="true"/);
});
