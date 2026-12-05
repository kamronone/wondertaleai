import test from "node:test";
import assert from "node:assert/strict";
import ts from "typescript";
import {readFileSync} from "node:fs";
const src=readFileSync(new URL("../src/telegram_admin_contract.ts",import.meta.url),"utf8");
const js=ts.transpileModule(src,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {parseTelegramOverview,metricGroups}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
test("disabled metrics are null, never fake zeroes",()=>{
 const value={mode:"preview",checked_at:"2026-12-05T00:00:00Z",bot_configured:false,webhook_enabled:false,worker_health:"unknown",broadcast_available:false,groups:Object.fromEntries(Object.keys(metricGroups).map(key=>[key,{enabled:false,counts:null}]))};
 assert.deepEqual(parseTelegramOverview(value),value);
 assert.equal(parseTelegramOverview({...value,mode:"production"}),null);
 assert.equal(parseTelegramOverview({...value,broadcast_available:true}),null);
 assert.equal(parseTelegramOverview({...value,groups:{...value.groups,accounts:{enabled:false,counts:{linked:0}}}}),null);
});
