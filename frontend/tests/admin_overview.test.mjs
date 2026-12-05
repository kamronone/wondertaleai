import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
const {code}=transformSync(read("../src/admin_overview.ts"),{loader:"ts",format:"esm"});
const {parseAdminOverview}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const valid=()=>({mode:"preview",scope:"current_database",accounts:{total:2,verified:1},books:{total:0},jobs:{text:{total:2,queued:1,processing:0,completed:1,needs_review:0,other:0},illustrations:{total:0,queued:0,processing:0,completed:0,needs_review:0,other:0}}});
test("overview validates and strips unexpected fields",()=>{
 const v=valid();v.accounts.email="private@example.test";assert.deepEqual(parseAdminOverview(v),valid());
});
test("overview rejects invalid counts and scope",()=>{
 for(const mutate of [v=>v.mode="production",v=>v.accounts.verified=3,v=>v.books.total=-1,v=>v.books.total="0",v=>v.jobs.text.total=1,v=>v.jobs.text.queued=Infinity]){
  const v=valid();mutate(v);assert.throws(()=>parseAdminOverview(v));
 }
});
test("real overview is opt-in, session-bound, uncached and never falls back to demo",()=>{
 const main=read("../src/main.tsx"),panel=read("../src/AdminOverviewPanel.tsx");
 assert.match(main,/VITE_ENABLE_ADMIN_OVERVIEW==="true"&&privateToken&&API&&<DeferredPanel key=\{privateToken\} lang=\{lang\}><AdminOverviewPanel/);
 assert.match(panel,/Authorization:"Bearer "\+session/);
 assert.match(panel,/cache:"no-store",signal:controller.signal/);
 assert.match(panel,/return \(\)=>\{window.clearTimeout\(timer\);controller.abort\(\);\}/);
 assert.match(panel,/response.status===401\|\|response.status===403/);
 assert.doesNotMatch(panel,/localStorage|sessionStorage|demo=\{true\}/);
});

test("preview admin mounts only the selected authorized feature and bounds overview loading",()=>{
 const panel=read("../src/AdminOverviewPanel.tsx"),css=read("../src/admin-overview.css"),demoCss=read("../src/billing-dashboard.css");
 assert.match(panel,/status==="ready"&&data&&<>/);
 assert.match(panel,/aria-pressed=\{section===key\}/);
 for(const [key,flag] of [["operations","OPERATIONS"],["usage","AI_USAGE"],["review","REVIEW"],["accounts","ACCOUNTS"]]){
  assert.ok(panel.includes('section==="'+key+'"&&import.meta.env.VITE_ENABLE_ADMIN_'+flag+'==="true"'));
 }
 assert.match(panel,/controller.abort\(\);setStatus\("unavailable"\);\},15000/);
 assert.match(panel,/credentials:"omit"/);
 assert.match(css,/\.admin-overview-nav\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)\}/);
 assert.match(demoCss,/:not\(\.admin-section-filters\)\{display:flex/);
});
