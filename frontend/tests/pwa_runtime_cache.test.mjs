import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../public/sw.js", import.meta.url), "utf8");
const origin = "https://wondertale.example";
const path = "/assets/index-abc.js";
function response(type = "application/javascript", extra = {}) {
  return {ok:true, status:200, type:"basic", redirected:false,
    headers:new Headers({"Content-Type":type}), clone(){return this;}, ...extra};
}
function harness({network=response(), cached, canonical, failure, keys=[], offline=false} = {}) {
  const handlers = {}, writes = [], deletes = [], calls = [];
  const store = {
    async match(request,options){calls.push("match");if(failure==="match")throw Error("Storage unavailable");return options?.ignoreVary ? canonical : cached;},
    async put(request, value){if(failure==="put")throw Error("Quota exceeded");writes.push(value);}
  };
  const caches = {
    async open(){if(failure==="open")throw Error("Storage unavailable");return store;},
    async keys(){return keys;}, async delete(key){deletes.push(key);return true;}
  };
  const self = {location:{origin},addEventListener(name,fn){handlers[name]=fn;},clients:{async claim(){}}};
  vm.runInNewContext(source,{self,caches,URL,Response,fetch:async()=>{calls.push("fetch");if(offline)throw Error("offline");return network;}});
  return {writes,deletes,calls,dispatch(url=path,headers={},method="GET",cache="default",mode="cors"){
    let result;handlers.fetch({request:{url:origin+url,method,cache,mode,headers:new Headers(headers)},respondWith(p){result=p;}});return result;
  },activate(){let result;handlers.activate({waitUntil(p){result=p;}});return result;}};
}

test("valid public script is cached and valid cached asset avoids network",async()=>{
  const h=harness();await h.dispatch();assert.equal(h.writes.length,1);
  const c=response();const offline=harness({cached:c});assert.equal(await offline.dispatch(),c);assert.deepEqual(offline.calls,["match"]);
});
test("HTML SPA rewrite is not cached and invalid cached HTML is ignored",async()=>{
  const h=harness({network:response("text/html")});await h.dispatch();assert.equal(h.writes.length,0);
  const fresh=harness({cached:response("text/html")});await fresh.dispatch();assert.deepEqual(fresh.calls,["match","fetch"]);
});
for(const [label,network] of [
  ["private",response(undefined,{headers:new Headers({"Content-Type":"application/javascript","Cache-Control":"max-age=60, private"})})],
  ["no-store",response(undefined,{headers:new Headers({"Content-Type":"application/javascript","Cache-Control":"no-store"})})],
  ["no-cache",response(undefined,{headers:new Headers({"Content-Type":"application/javascript","Cache-Control":"no-cache"})})],
  ["redirect",response(undefined,{redirected:true})],
  ["partial",response(undefined,{status:206})],
  ["opaque",response(undefined,{type:"opaque"})]
])test(label+" response is delivered but not stored",async()=>{const h=harness({network});assert.equal(await h.dispatch(),network);assert.equal(h.writes.length,0);});
for(const failure of ["open","match","put"])test("network still works when cache "+failure+" fails",async()=>{const network=response();const h=harness({network,failure});assert.equal(await h.dispatch(),network);});
test("query variants, ranges, authenticated and non-GET requests bypass runtime caching",()=>{
  const h=harness();assert.equal(h.dispatch(path+"?token=synthetic"),undefined);assert.equal(h.dispatch(path,{Range:"bytes=0-5"}),undefined);assert.equal(h.dispatch(path,{Authorization:"Bearer synthetic"}),undefined);assert.equal(h.dispatch(path,{},"POST"),undefined);assert.equal(h.dispatch("/api/books"),undefined);
});
test("activation preserves explicit downloads and unrelated caches",async()=>{
  const h=harness({keys:["wondertale-public-v21","wondertale-public-v25","wondertale-offline-stories-v1","wondertale-offline-films-v1","unrelated"]});await h.activate();assert.deepEqual(h.deletes,["wondertale-public-v21"]);
});

const pngPath="/images/classics/red-hood/pages/page-1.png";
const gifPath="/images/classics/red-hood/animations/red-hood-walk-wave.gif";
for(const [imagePath,mime] of [[pngPath,"image/png"],[gifPath,"image/gif"]]){
 test(mime+" network-first paths reject query and range requests",()=>{
  const h=harness();assert.equal(h.dispatch(imagePath+"?token=synthetic"),undefined);assert.equal(h.dispatch(imagePath,{Range:"bytes=0-5"}),undefined);
 });
 test(mime+" valid image survives unavailable Cache Storage",async()=>{
  const network=response(mime);const h=harness({network,failure:"open"});
  assert.equal(await h.dispatch(imagePath),network);
 });
 test(mime+" private, redirected and partial images never enter cache",async()=>{
  for(const network of [response(mime,{headers:new Headers({"Content-Type":mime,"Cache-Control":"private"})}),response(mime,{redirected:true}),response(mime,{status:206}),response(mime,{headers:new Headers({"Content-Type":mime,"Content-Range":"bytes 0-3/10"})})]){
   const h=harness({network});assert.equal(await h.dispatch(imagePath),network);assert.equal(h.writes.length,0);
  }
 });
 test(mime+" invalid cached HTML is ignored and complete cached image is usable",async()=>{
  const network=response("text/html");
  assert.equal(await harness({network,cached:response("text/html")}).dispatch(imagePath),network);
  const cached=response(mime);assert.equal(await harness({network,cached}).dispatch(imagePath),cached);
 });
}

test("explicit refresh and no-store requests bypass the service worker cache",()=>{
  const h=harness({cached:response()});
  for(const mode of ["reload","no-store"]){
    assert.equal(h.dispatch(path,{},"GET",mode),undefined);
    assert.equal(h.dispatch(pngPath,{},"GET",mode),undefined);
  }
  assert.deepEqual(h.calls,[]);
});


test("offline public shell navigation survives normal and reload cache modes",async()=>{
 const cached=response("text/html");
 for(const cache of ["default","no-cache","reload"]){
  const h=harness({cached,offline:true});
  assert.equal(await h.dispatch("/",{},"GET",cache,"navigate"),cached);
  assert.deepEqual(h.calls,["fetch","match"]);
  assert.equal(h.writes.length,0);
 }
 const network=response("text/html");
 const online=harness({network,cached});
 assert.equal(await online.dispatch("/",{},"GET","reload","navigate"),network);
 assert.deepEqual(online.calls,["fetch"]);
});
test("offline navigation never serves a shell to private or explicit no-store routes",()=>{
 const h=harness({cached:response("text/html"),offline:true});
 for(const path of ["/api/me","/auth/login","/account","/admin","/unknown","/?token=synthetic"]){
  assert.equal(h.dispatch(path,{},"GET","reload","navigate"),undefined);
 }
 assert.equal(h.dispatch("/",{},"GET","no-store","navigate"),undefined);
 assert.equal(h.dispatch("/",{Authorization:"Bearer synthetic"},"GET","reload","navigate"),undefined);
 assert.deepEqual(h.calls,[]);
});
test("unavailable shell cache returns a network error without a private fallback",async()=>{
 const h=harness({offline:true,failure:"open"});
 assert.equal((await h.dispatch("/",{},"GET","reload","navigate")).type,"error");
});


test("installed hashed JS and CSS accept no-cache on reads but not runtime writes",async()=>{
 for(const [url,mime] of [["/assets/index-abc123xyz.js","application/javascript"],["/assets/react-runtime-abc123xyz.js","text/javascript"],["/assets/CartoonStudio-abc123xyz.css","text/css"]]){
  const cached=response(mime,{headers:new Headers({"Content-Type":mime,"Cache-Control":"no-cache"})});
  const h=harness({cached,offline:true});
  assert.equal(await h.dispatch(url),cached);
  assert.deepEqual(h.calls,["match"]);
  const runtime=harness({network:cached});
  assert.equal(await runtime.dispatch(url),cached);
  assert.equal(runtime.writes.length,0);
 }
});

test("installed build assets still reject private, no-store and wrong MIME cache responses",async()=>{
 const url="/assets/index-abc123xyz.js";
 for(const [mime,policy] of [["application/javascript","private, no-cache"],["application/javascript","no-store"],["text/html","no-cache"]]){
  const cached=response(mime,{headers:new Headers({"Content-Type":mime,"Cache-Control":policy})});
  await assert.rejects(harness({cached,offline:true}).dispatch(url),/offline/);
 }
 const unhashed=response("application/javascript",{headers:new Headers({"Content-Type":"application/javascript","Cache-Control":"no-cache"})});
 await assert.rejects(harness({cached:unhashed,offline:true}).dispatch("/assets/unversioned.js"),/offline/);
});


test("hashed installed resources survive browser reload without opening no-store or query boundaries",async()=>{
 const url="/assets/index-abc123xyz.js";
 const cached=response("text/javascript",{headers:new Headers({"Content-Type":"text/javascript","Cache-Control":"no-cache"})});
 const h=harness({cached,offline:true});
 assert.equal(await h.dispatch(url,{},"GET","reload"),cached);
 assert.equal(h.dispatch(url,{},"GET","no-store"),undefined);
 assert.equal(h.dispatch(url+"?private=synthetic",{},"GET","reload"),undefined);
 assert.equal(h.dispatch(url,{Authorization:"Bearer synthetic"},"GET","reload"),undefined);
 assert.equal(h.dispatch(url,{Range:"bytes=0-2"},"GET","reload"),undefined);
 assert.deepEqual(h.calls,["match"]);
});

test("canonical hashed resource lookup handles Vary Origin but rejects private variants",async()=>{
 const url="/assets/index-abc123xyz.js";
 for(const vary of ["Origin","Origin, Accept-Encoding",""]){
  const canonical=response("text/javascript",{headers:new Headers({"Content-Type":"text/javascript","Cache-Control":"no-cache","Vary":vary})});
  const h=harness({canonical,offline:true});
  assert.equal(await h.dispatch(url),canonical);
  assert.deepEqual(h.calls,["match","match"]);
 }
 for(const vary of ["Cookie","Authorization","*","Origin, Cookie"]){
  const canonical=response("text/javascript",{headers:new Headers({"Content-Type":"text/javascript","Vary":vary})});
  await assert.rejects(harness({canonical,offline:true}).dispatch(url),/offline/);
 }
});


test("account-dependent Vary responses never enter or leave public runtime cache",async()=>{
 for(const vary of ["Cookie","Authorization","Proxy-Authorization","*","Origin, cOoKiE","Accept-Encoding, Authorization"]){
  const value=response("application/javascript",{headers:new Headers({"Content-Type":"application/javascript","Vary":vary})});
  const online=harness({network:value});
  assert.equal(await online.dispatch(),value);
  assert.equal(online.writes.length,0);
  await assert.rejects(harness({cached:value,offline:true}).dispatch(),/offline/);
  await assert.rejects(harness({cached:value,offline:true}).dispatch("/assets/index-abc123xyz.js"),/offline/);
 }
 const publicVariant=response("application/javascript",{headers:new Headers({"Content-Type":"application/javascript","Vary":"Origin, Accept-Encoding"})});
 const allowed=harness({network:publicVariant});
 await allowed.dispatch();
 assert.equal(allowed.writes.length,1);
 assert.equal(await harness({cached:publicVariant,offline:true}).dispatch(),publicVariant);
});
