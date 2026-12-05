import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/admin_usage.ts"),{loader:"ts",format:"esm"});
const {parseAdminUsage}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const q={used:1,configured_cap:2};
const v={mode:"preview",day_utc:"2026-11-29",currency:"USD",unit:"micro_usd",stories:q,text_attempts:q,illustrations:q,photo_budget:{reserved_micro_usd:900000,configured_cap_micro_usd:1000000},image_charge_reviews:{scope:"retained_records_all_time",total:2,charged:1,not_charged:0,unknown:1,unreviewed_terminal:2,confirmed_micro_usd:120000},provider_total_micro_usd:null};
test("usage never substitutes reservations for total provider costs",()=>{
 const result=parseAdminUsage(v);assert.equal(result.photo_budget.reserved_micro_usd,900000);assert.equal(result.image_charge_reviews.confirmed_micro_usd,120000);
 assert.throws(()=>parseAdminUsage({...v,provider_total_micro_usd:0}));
 assert.throws(()=>parseAdminUsage({...v,stories:{used:-1,configured_cap:10}}));
 assert.throws(()=>parseAdminUsage({...v,image_charge_reviews:{...v.image_charge_reviews,total:99}}));
});
test("usage panel is opt-in and authenticated",()=>{const s=read("../src/AdminUsagePanel.tsx");assert.match(s,/Authorization:"Bearer "\+session/);assert.match(s,/cache:"no-store"/);assert.match(read("../src/AdminOverviewPanel.tsx"),/VITE_ENABLE_ADMIN_AI_USAGE==="true"/);});
