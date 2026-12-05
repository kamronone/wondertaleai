import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/private_library.ts"),{loader:"ts",format:"esm"});
const {checkPrivateAuthorization,FamilyTimeRequiredError}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test("family denial retains account while expired sessions remain distinguishable",async()=>{
 const deny=new Response(JSON.stringify({detail:{code:"family_time_required"}}),{status:403});
 await assert.rejects(checkPrivateAuthorization(deny),FamilyTimeRequiredError);
 assert.equal((await deny.json()).detail.code,"family_time_required");
 await assert.rejects(checkPrivateAuthorization(new Response("",{status:401})),/authorization expired/);
 await assert.rejects(checkPrivateAuthorization(new Response("Forbidden",{status:403})),/authorization expired/);
 await checkPrivateAuthorization(new Response("{}",{status:200}));
});
test("login defers bulk content when timer is enabled, without clearing pending metadata",()=>{
 const main=read("../src/main.tsx");
 assert.ok(main.includes("const remote=timeLimitEnabled?[]:await loadPrivateBooks(API,token)"));
 assert.ok(main.includes('setTab(timeLimitEnabled?"account":"home")'));
 assert.ok(main.includes("timeGate.blocked||(tab!=="));
 assert.ok(main.includes("pendingProgress.current=normalizePendingProgress"));
});
