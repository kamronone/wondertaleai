import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/family_reading_summary.ts"),{loader:"ts",format:"esm"});
const {familyReadingSummary}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("counts real progress from unique books, not invented minutes",()=>{
 const pages=[1,2,3];
 const result=familyReadingSummary([{id:"a",pages,lastPage:2,favorite:true},{id:"b",pages,lastPage:1},{id:"c",pages,lastPage:0},{id:"a",pages,lastPage:2},{id:"bad",pages,lastPage:99},{id:"single",pages:[1],lastPage:0},{id:"empty",pages:[]}]);
 assert.deepEqual(result,{books:5,inProgress:1,finalPage:1,favorites:1});
 assert.deepEqual(familyReadingSummary([]),{books:0,inProgress:0,finalPage:0,favorites:0});
});
test("dashboard is authenticated and reuses account library and device preferences",()=>{
 const main=read("../src/main.tsx");
 assert.ok(main.includes('{privateToken&&<ParentDashboard key={privateToken}'));
 assert.ok(main.includes('books={remoteBooks} stale={!libraryLoaded||!isOnline||libraryRefreshError||syncBusy} preferences={familyReadingPreferences}'));
 assert.match(main,/onToggle=\{changeFamilyReadingPreference\}/);
 assert.doesNotMatch(read("../src/ParentDashboard.tsx"),/fetch\(|localStorage|sessionStorage|indexedDB/);
});

test("family progress shows only observed final-page positions and never divides by zero",()=>{
 const panel=read("../src/ParentDashboard.tsx");
 assert.match(panel,/stats\.books>0&&<div className="parent-dashboard-progress"/);
 assert.match(panel,/progress value=\{stats\.finalPage\} max=\{stats\.books\}/);
 assert.match(panel,/Последняя страница не подтверждает полное прочтение/);
});
