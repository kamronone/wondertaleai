import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import {readFileSync} from "node:fs";
const source=readFileSync(new URL("../public/sw.js",import.meta.url),"utf8");
function harness({cached,network}={}){
 const handlers={},added=[],writes=[];
 const store={async addAll(paths){added.push(...paths);},async add(){},async match(path){if(path==="/index.html")return {text:async()=>'<script src="/assets/index-a.js"></script>'};if(typeof path==="string")return undefined;return cached;},async put(path,response){writes.push(path.url);}};
 const self={location:{origin:"https://example.test"},addEventListener(name,fn){handlers[name]=fn;}};
 vm.runInNewContext(source,{self,caches:{async open(){return store;}},URL,Response,fetch:async()=>{if(!network)throw Error("offline");return network;}});
 return {added,writes,install(){let result;handlers.install({waitUntil(p){result=p;}});return result;},request(path){let result;handlers.fetch({request:{url:"https://example.test"+path,method:"GET",mode:"cors",headers:new Headers()},respondWith(p){result=p;}});return result;}};
}
function manifest(type="application/manifest+json"){
 return {ok:true,status:200,type:"basic",redirected:false,headers:new Headers({"Content-Type":type}),clone(){return this;}};
}
test("installation caches both Apple and maskable icons at canonical URLs",async()=>{
 const h=harness();await h.install();for(const path of ["/manifest.webmanifest","/icons/icon-192.png","/icons/icon-512.png","/icons/apple-touch-icon.png","/icons/icon-maskable-512.png"])assert.ok(h.added.includes(path));
});
test("manifest is served from its own public cache offline",async()=>{
 const cached=manifest();const h=harness({cached});assert.equal(await h.request("/manifest.webmanifest"),cached);
});
test("HTML rewrites are not cached as manifests",async()=>{
 const h=harness({network:manifest("text/html")});await h.request("/manifest.webmanifest");assert.deepEqual(h.writes,[]);
});
test("JSON manifest responses are eligible and query variants bypass",async()=>{
 const h=harness({network:manifest("application/json")});await h.request("/manifest.webmanifest");assert.deepEqual(h.writes,["https://example.test/manifest.webmanifest"]);assert.equal(h.request("/manifest.webmanifest?v=2"),undefined);
});
