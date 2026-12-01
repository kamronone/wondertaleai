// A real Chromium Service Worker and fresh document, with network disabled.
// Local built application only. No accounts, paid providers or remote hosts.
import assert from "node:assert/strict";
import {chromium} from "playwright";

const base=new URL(process.argv[2]??"http://127.0.0.1:4173");
assert.ok(base.protocol==="http:"&&["localhost","127.0.0.1"].includes(base.hostname)&&
  !base.username&&!base.password&&base.pathname==="/"&&!base.search&&!base.hash,
  "Use only the isolated local build origin");

const browser=await chromium.launch();
try{
  const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:"allow"});
  // Do not intercept same-origin navigations: Playwright interception can
  // disable the HTTP cache and change request modes under offline emulation.
  // The local build has no real API credentials; block external requests.
  await context.route(url=>url.origin!==base.origin,route=>route.abort());
  const page=await context.newPage();
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  page.setDefaultTimeout(15000);
  await page.goto(base.origin+"/",{waitUntil:"load"});
  await page.locator(".welcome-skip, .shell .hero").first().waitFor({state:"visible"});
  if(await page.locator(".welcome-skip").isVisible())await page.locator(".welcome-skip").click();
  await page.locator(".shell .hero").waitFor({state:"visible"});
  await page.waitForFunction(async()=>{
    const registration=await navigator.serviceWorker.getRegistration("/");
    return registration?.active?.state==="activated";
  },null,{timeout:45000});
  // The first installation does not claim open documents. A fresh navigation
  // must actually be controlled before testing the installed application.
  await page.reload({waitUntil:"load"});
  await page.waitForFunction(()=>navigator.serviceWorker.controller!==null);
  await page.locator(".shell .hero .primary-button").click();
  await page.locator(".create-page .form-grid input").fill("Offline QA");
  await page.locator(".wizard-step-one-next").click();
  await page.locator(".wizard-step-two-prompt textarea").fill("A friendly fox helps a little star find its way home.");
  await page.locator(".wizard-step-two-v4 .wizard-step-actions .primary-button").click();
  await page.locator(".device-save-option input").check();
  await page.locator(".wizard-step-three-consents .consent:not(.legal-consent) input").check();
  await page.locator(".legal-consent input").check();
  await page.locator(".wizard-step-three-actions button[type=submit]").click();
  await page.locator(".reader-page").waitFor({state:"visible"});
  await page.locator(".pager > button:last-child").click();
  await page.waitForFunction(()=>/^2\s*\//.test(document.querySelector(".pager-mobile-current")?.textContent??""));
  const before=await page.evaluate(async()=>{
    const names=await caches.keys();
    const paths=[];
    for(const name of names)for(const request of await (await caches.open(name)).keys()){
      const url=new URL(request.url);
      const cached=await (await caches.open(name)).match(request);
      paths.push({origin:url.origin,path:url.pathname,auth:request.headers.has("Authorization"),policy:cached?.headers.get("Cache-Control"),mime:cached?.headers.get("Content-Type"),vary:cached?.headers.get("Vary"),type:cached?.type});
    }
    return {names,paths};
  });
  assert.ok(before.names.some(name=>/^wondertale-public-v\d+-[a-f0-9]{64}$/.test(name)),"stamped shell cache exists");
  assert.ok(before.paths.some(item=>item.path==="/index.html"),"cached HTML");
  assert.ok(before.paths.some(item=>/^\/assets\/.*\.js$/.test(item.path)),"cached JavaScript");
  assert.ok(before.paths.some(item=>/^\/assets\/.*\.css$/.test(item.path)),"cached CSS");
  const privateEntry=item=>item.origin!==base.origin||item.auth||/^\/(?:api|auth|account|admin)(?:\/|$)/.test(item.path);
  assert.ok(!before.paths.some(privateEntry),"no private/cross-origin cache entries");
  console.log("Installed public build resources",JSON.stringify(before.paths.filter(item=>/^\/assets\/.*\.(js|css)$/.test(item.path))));
  // Record the actual controller before closing the only application tab.
  assert.equal(new URL(await page.evaluate(()=>navigator.serviceWorker.controller.scriptURL)).pathname,"/sw.js");
  // Remove Playwright interception only after network is disabled.
  // Routing disables HTTP caching and may alter subresource cache modes.
  await context.setOffline(true);
  await context.unrouteAll({behavior:"wait"});
  await page.close();
  const reopened=await context.newPage();
  reopened.on("pageerror",error=>{errors.push(error.message);console.error("Offline JS error",error.message);});
  reopened.on("requestfailed",request=>{
    const url=new URL(request.url());
    if(url.origin===base.origin&&url.pathname.startsWith("/assets/"))
      console.error("Offline build resource failed",url.pathname,request.failure()?.errorText);
  });
  reopened.setDefaultTimeout(15000);
  const response=await reopened.goto(base.origin+"/",{waitUntil:"domcontentloaded"});
  assert.ok(response?.fromServiceWorker(),"fresh offline navigation must come from the Service Worker");
  assert.equal(await reopened.evaluate(()=>navigator.onLine),false);
  assert.ok(await reopened.evaluate(()=>!!navigator.serviceWorker.controller));
  try{
    await reopened.locator(".shell .hero").waitFor({state:"visible"});
  }catch(error){
    console.error("Offline shell diagnostics",JSON.stringify(await reopened.evaluate(()=>({
      rootChildren:document.getElementById("root")?.childElementCount,
      onboarding:!!document.querySelector(".welcome-skip"),
      scripts:[...document.querySelectorAll("script[src]")].map(script=>new URL(script.src).pathname),
      controller:!!navigator.serviceWorker.controller
    }))));
    throw error;
  }
  await reopened.locator(".offline-status-banner").waitFor({state:"visible"});
  await reopened.locator(".quick-actions > button:first-child").click();
  await reopened.locator(".library-concept-chips button:nth-child(3)").click();
  const stored=reopened.locator(".library-page .book-tile");
  await stored.first().waitFor({state:"visible"});
  assert.equal(await stored.count(),1);
  await stored.first().click();
  await reopened.locator(".reader-page").waitFor({state:"visible"});
  assert.match(await reopened.locator(".pager-mobile-current").textContent(),/^2\s*\//);
  await reopened.locator(".pager > button:last-child").click();
  await reopened.waitForFunction(()=>/^3\s*\//.test(document.querySelector(".pager-mobile-current")?.textContent??""));
  const privateRequestFailed=await reopened.evaluate(async()=>{
    try{await fetch("/api/me",{cache:"no-store",credentials:"omit"});return false;}
    catch{return true;}
  });
  assert.equal(privateRequestFailed,true,"private API must not receive a cached shell");
  const after=await reopened.evaluate(async()=>{
    const paths=[];
    for(const name of await caches.keys())for(const request of await (await caches.open(name)).keys()){
      const url=new URL(request.url);
      paths.push({origin:url.origin,path:url.pathname,auth:request.headers.has("Authorization")});
    }
    return paths;
  });
  assert.ok(!after.some(privateEntry),"offline operation creates no private cache entries");
  assert.deepEqual(errors,[],"uncaught browser errors");
  console.log("PASS Chromium PWA offline fresh navigation, saved story, page progress and private cache boundary");

  // Test the explicit classic-art download separately from the basic demo.
  await context.setOffline(false);
  await context.route(url=>url.origin!==base.origin,route=>route.abort());
  await reopened.goto(base.origin+"/",{waitUntil:"load"});
  await reopened.locator(".shell .hero").waitFor({state:"visible"});
  const classic=reopened.locator(".classic-card").filter({has:reopened.locator('img[src="/images/classics/red-hood.svg"]')});
  await classic.click();
  await reopened.locator(".create-page .form-grid input").fill("Classic QA");
  await reopened.locator(".wizard-step-one-next").click();
  await reopened.locator(".wizard-step-two-v4 .wizard-step-actions .primary-button").click();
  await reopened.locator(".device-save-option input").check();
  await reopened.locator(".wizard-step-three-consents .consent:not(.legal-consent) input").check();
  await reopened.locator(".legal-consent input").check();
  await reopened.locator(".wizard-step-three-actions button[type=submit]").click();
  await reopened.locator(".reader-page").waitFor({state:"visible"});
  await reopened.locator('.reader-mode-controls button[aria-controls="reader-display-options"]').click();
  const download=reopened.locator(".reader-offline-art-option button");
  await download.waitFor({state:"visible"});
  await download.click();
  const artPaths=Array.from({length:8},(_,index)=>"/images/classics/red-hood/pages/page-"+(index+1)+".png");
  await reopened.waitForFunction(async paths=>{
    const cache=await caches.open("wondertale-offline-stories-v1");
    return (await Promise.all(paths.map(path=>cache.match(path)))).every(response=>response?.status===200&&response.headers.get("Content-Type")?.startsWith("image/png"));
  },artPaths,{timeout:90000});
  await reopened.waitForFunction(()=>document.querySelector(".reader-offline-art-option button")?.disabled===true &&
    !document.querySelector(".reader-offline-art-option [role=alert]") &&
    /сохранены офлайн|oflayn saqlandi|saved offline/i.test(document.querySelector(".reader-offline-art-option button")?.textContent??""));
  const savedHashes=await reopened.evaluate(async paths=>{
    const cache=await caches.open("wondertale-offline-stories-v1");
    return Promise.all(paths.map(async path=>{
      const response=await cache.match(path);
      const bytes=await response.arrayBuffer();
      const digest=await crypto.subtle.digest("SHA-256",bytes);
      return Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,"0")).join("");
    }));
  },artPaths);
  // Remove only public-shell duplicates in this disposable browser context.
  // The explicit download cache must independently serve the images.
  await reopened.evaluate(async paths=>{
    for(const name of await caches.keys()){
      if(!/^wondertale-public-v\d+-[a-f0-9]{64}$/.test(name))continue;
      const cache=await caches.open(name);
      for(const path of paths)await cache.delete(path,{ignoreVary:true});
    }
  },artPaths);
  await context.setOffline(true);
  await context.unrouteAll({behavior:"wait"});
  await reopened.close();
  const classicOffline=await context.newPage();
  classicOffline.on("pageerror",error=>errors.push(error.message));
  classicOffline.setDefaultTimeout(15000);
  const offlineArtResponse=await classicOffline.goto(base.origin+"/",{waitUntil:"domcontentloaded"});
  assert.ok(offlineArtResponse?.fromServiceWorker());
  assert.equal(await classicOffline.evaluate(()=>navigator.onLine),false);
  await classicOffline.locator(".quick-actions > button:first-child").click();
  const savedClassic=classicOffline.locator('.library-page .book-tile[aria-label*="Classic QA"]');
  await savedClassic.first().waitFor({state:"visible"});
  assert.equal(await savedClassic.count(),1);
  await savedClassic.click();
  await classicOffline.locator(".reader-page").waitFor({state:"visible"});
  const restoredHashes=await classicOffline.evaluate(async paths=>{
    return Promise.all(paths.map(async path=>{
      const response=await fetch(path,{cache:"no-cache",credentials:"omit",redirect:"error"});
      if(!response.ok||!response.headers.get("Content-Type")?.startsWith("image/png"))throw Error("Offline PNG unavailable: "+path);
      const bytes=await response.arrayBuffer();
      const signature=Array.from(new Uint8Array(bytes,0,8)).join(",");
      if(signature!=="137,80,78,71,13,10,26,10")throw Error("Invalid PNG: "+path);
      const digest=await crypto.subtle.digest("SHA-256",bytes);
      return Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,"0")).join("");
    }));
  },artPaths);
  assert.deepEqual(restoredHashes,savedHashes,"offline illustrations match explicitly downloaded bytes");
  assert.deepEqual(errors,[],"uncaught browser errors including classic reader");
  console.log("PASS eight explicitly downloaded Red Riding Hood PNGs offline with matching SHA-256");
  await context.close();
}finally{
  await browser.close();
}
