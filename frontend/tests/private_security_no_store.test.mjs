import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

const app=readFileSync(new URL("../src/main.tsx",import.meta.url),"utf8");
const api=readFileSync(new URL("../src/private_library.ts",import.meta.url),"utf8");
const queue=readFileSync(new URL("../src/offline_queue.ts",import.meta.url),"utf8");
const sw=readFileSync(new URL("../public/sw.js",import.meta.url),"utf8");

test("all direct private actions are no-store",()=>{
  assert.match(app,/fetch\(API\+"\/api\/auth\/logout",\{method:"POST",cache:"no-store"/);
  assert.match(app,/fetch\(API\+"\/api\/books\/generate",\{\s*method:"POST",\s*cache:"no-store"/);
  assert.match(app,/fetch\(API\+"\/api\/books\/"\+book\.id,\{method:"DELETE",cache:"no-store"/);
});
test("private API reads and offline parent verification bypass HTTP caches",()=>{
  assert.match(api,/cache:"no-store",\s*headers:\{"Authorization"/);
  assert.match(queue,/fetch\(api\+"\/api\/me",\{\s*cache:"no-store"/);
});
test("service worker never intercepts auth or API paths",()=>{
  assert.match(sw,/const PRIVATE_PATH = \/\^/);
  assert.match(sw,/PRIVATE_PATH\.test\(url\.pathname\)/);
  assert.match(sw,/request\.headers\.has\("Authorization"\)/);
});

test("admin routes bypass the offline application shell",()=>{
 const expression=sw.match(/const PRIVATE_PATH = (\/[^\n]+\/);/);
 assert.ok(expression);
 const pattern=new RegExp(expression[1].slice(1,-1));
 for(const path of ["/admin","/admin/","/admin/users","/api/admin/overview","/api","/auth","/account"])assert.ok(pattern.test(path),path);
 assert.equal(pattern.test("/images/admin-example.png"),false);
});
test("billing admin requests refuse redirects",()=>{
 const dashboard=readFileSync(new URL("../src/BillingDashboard.tsx",import.meta.url),"utf8");
 assert.match(dashboard,/cache:"no-store",signal:controller.signal,redirect:"error"/);
});


test("Netlify permits local narration without opening other sensitive device APIs",()=>{
 const config=readFileSync(new URL("../../netlify.toml",import.meta.url),"utf8");
 const narration=readFileSync(new URL("../src/CartoonNarration.tsx",import.meta.url),"utf8");
 assert.match(config,/Permissions-Policy = "camera=\(\), microphone=\(self\), geolocation=\(\), payment=\(\)"/);
 assert.match(config,/X-Frame-Options = "DENY"/);
 assert.match(config,/Referrer-Policy = "no-referrer"/);
 assert.match(narration,/!consent\|\|disabled\|\|document.hidden/);
 assert.match(narration,/getUserMedia\(\{audio:true,video:false\}\)/);
 assert.match(narration,/stopNarrationTracks\(job.stream\)/);
 assert.doesNotMatch(narration,/fetch\(|localStorage|sessionStorage|indexedDB/);
});
