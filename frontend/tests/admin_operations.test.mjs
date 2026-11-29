import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/admin_operations.ts"),{loader:"ts",format:"esm"});
const {parseOpsStatus,parseOpsPage}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const status={mode:"preview",checked_at:"2026-11-29T00:00:00Z",api:"reachable",database:"reachable",text_enabled_in_config:true,image_worker_enabled_in_config:false,illustrations_paused:null,worker_health:"unknown",provider_health:"unknown"};
test("diagnostics cannot claim live worker health",()=>{
 assert.equal(parseOpsStatus(status).illustrations_paused,null);
 assert.throws(()=>parseOpsStatus({...status,worker_health:"healthy"}));
});
test("event cursor preserves bigint and validates order",()=>{
 const row={id:"9223372036854775806",actor_id:null,target_id:null,affected:2,created_at:status.checked_at,action:"revoke_sessions"};
 const page={available:true,items:[row],next_cursor:null};
 assert.equal(parseOpsPage(page,"9223372036854775807").items[0].id,row.id);
 assert.throws(()=>parseOpsPage(page,row.id));
 assert.throws(()=>parseOpsPage({...page,available:false},null));
});
test("operations is authenticated and read-only",()=>{
 const s=read("../src/AdminOperationsPanel.tsx");
 assert.match(s,/Authorization:"Bearer "\+session/);
 assert.doesNotMatch(s,/method:"POST"|localStorage|sessionStorage/);
 assert.match(read("../src/AdminOverviewPanel.tsx"),/VITE_ENABLE_ADMIN_OPERATIONS==="true"/);
});
