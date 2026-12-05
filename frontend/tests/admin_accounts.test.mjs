import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/admin_accounts.ts"),{loader:"ts",format:"esm"});
const {parseAccountPage,parseRevocation}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const id="11111111-1111-4111-8111-111111111111";
const row={id,created_at:"2026-11-29T00:00:00Z",verified:true,protected:false};
test("account directory validates types, order, cursor and strips extra fields",()=>{
 assert.deepEqual(parseAccountPage({items:[{...row,email:"private"}],next_cursor:null},null),{items:[row],next_cursor:null});
 for(const value of [{items:[row,row],next_cursor:null},{items:[row],next_cursor:id},{items:[{...row,protected:"false"}],next_cursor:null}])assert.throws(()=>parseAccountPage(value,null));
 assert.throws(()=>parseAccountPage({items:[row],next_cursor:null},id));
});
test("revocation result never claims permanent ban",()=>{
 assert.equal(parseRevocation({revoked_sessions:0,account_blocked:false}),0);
 assert.throws(()=>parseRevocation({revoked_sessions:1,account_blocked:true}));
 assert.throws(()=>parseRevocation({revoked_sessions:-1,account_blocked:false}));
});
test("mutations require explicit confirmation and protected account guard",()=>{
 const s=read("../src/AdminAccountsPanel.tsx");
 assert.match(s,/item.id===selected&&!item.protected/);
 assert.match(s,/onClick=\{\(\)=>void revoke\(\)\}/);
 assert.match(s,/if\(!target\|\|mutation.current\|\|status!=="ready"\)return/);
 assert.match(s,/method:"POST"/);
 assert.doesNotMatch(s,/localStorage|sessionStorage/);
 assert.match(read("../src/AdminOverviewPanel.tsx"),/VITE_ENABLE_ADMIN_ACCOUNTS==="true"/);
});
