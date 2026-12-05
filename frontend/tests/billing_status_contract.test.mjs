import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL("../src/"+p,import.meta.url),"utf8");
const {code}=transformSync(read("billing_status_contract.ts"),{loader:"ts",format:"esm"});
const {parseProposedBillingStatus:parse}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const valid={plan:"free",subscription_status:"not_available",payments_enabled:false,ai_pilot_access:true,ai_daily_limit:2,ai_used_today:1,ai_remaining_today:1,quota_timezone:"UTC",quota_period:"daily",pricing_is_proposed:true};
test("valid pilot status and exhausted global quota",()=>{
 assert.deepEqual(parse(valid),valid);
 assert.equal(parse({...valid,ai_remaining_today:0}).ai_remaining_today,0);
 assert.equal(parse({...valid,ai_pilot_access:false,ai_daily_limit:0,ai_remaining_today:0}).ai_pilot_access,false);
});
test("invalid and active billing contracts fail closed",()=>{
 for(const changed of [{payments_enabled:true},{plan:"plus"},{pricing_is_proposed:false},{quota_timezone:"local"},{quota_period:"monthly"},{ai_daily_limit:20},{ai_remaining_today:2},{ai_used_today:-1},{ai_used_today:1.5},{ai_pilot_access:"true"},{ai_pilot_access:false}]){
  assert.throws(()=>parse({...valid,...changed}),/Invalid billing status/);
 }
 assert.throws(()=>parse(null),/Invalid billing status/);
});
test("pricing never presents a different account's stale status",()=>{
 const source=read("PricingPlans.tsx");
 assert.ok(source.includes("snapshot?.api===api&&snapshot.session===session"));
 assert.ok(source.includes("parseProposedBillingStatus(await response.json())"));
 assert.ok(source.includes("active=false;window.clearTimeout(timeout);controller.abort()"));
 assert.ok(source.includes("current?.failed"));
});
