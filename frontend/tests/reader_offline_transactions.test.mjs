import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transform} from "esbuild";

const source=readFileSync(new URL("../src/reader_offline_art.ts",import.meta.url),"utf8");
const {code}=await transform(source,{loader:"ts",format:"esm",target:"es2022"});
const {classicOfflineArtUrls,downloadClassicOfflineArt,clearClassicOfflineArt,hasClassicOfflineArt}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const id="rapunzel", urls=classicOfflineArtUrls(id);
function png(extra={}){
 return new Response("synthetic",{status:200,headers:{"Content-Type":"image/png"},...extra});
}
async function browser(fn,{saved=new Map(),fetcher=async()=>png(),matchError,locks}={}){
 const keys=["window","caches","navigator","fetch"];
 const previous=keys.map(key=>Object.getOwnPropertyDescriptor(globalThis,key));
 const writes=[],deletes=[];
 const cache={match:async url=>{if(url===matchError)throw Error("unreadable");return saved.get(url);},put:async(url,value)=>{writes.push(url);saved.set(url,value);},delete:async url=>{deletes.push(url);return saved.delete(url);}};
 const values=[{caches:true},{open:async()=>cache},{onLine:true,locks},fetcher];
 try{
  keys.forEach((key,i)=>Object.defineProperty(globalThis,key,{configurable:true,writable:true,value:values[i]}));
  await fn({saved,writes,deletes});
 }finally{keys.forEach((key,i)=>previous[i]?Object.defineProperty(globalThis,key,previous[i]):delete globalThis[key]);}
}
for(const [name,bad] of [
 ["partial",()=>png({status:206})],
 ["fake MIME",()=>png({headers:{"Content-Type":"text/html; note=image/png"}})],
 ["private",()=>png({headers:{"Content-Type":"image/png","Cache-Control":"private"}})],
 ["no-store",()=>png({headers:{"Content-Type":"image/png","Cache-Control":"no-store"}})],
 ["redirected",()=>{const r=png();Object.defineProperty(r,"redirected",{value:true});return r;}]
])test(name+" response is never saved",async()=>{
 await browser(async({saved})=>{
  await assert.rejects(downloadClassicOfflineArt(id),/OFFLINE_IMAGE_FAILED/);
  assert.equal(saved.size,0);
 },{fetcher:async()=>bad()});
});
test("download keeps earlier pages and rolls back newly added pages on network failure",async()=>{
 const saved=new Map([[urls[0],png()]]);
 await browser(async({deletes})=>{
  await assert.rejects(downloadClassicOfflineArt(id),/OFFLINE_IMAGE_FAILED/);
  assert.deepEqual([...saved.keys()],[urls[0]]);
  assert.deepEqual(deletes,[urls[1]]);
 },{saved,fetcher:async(url,options)=>{assert.equal(options.credentials,"omit");assert.equal(options.redirect,"error");if(url===urls[2])throw Error("offline");return png();}});
});
test("unknown cache state is not overwritten or deleted",async()=>{
 const saved=new Map([[urls[0],png()],[urls[1],png()]]);
 await browser(async({writes,deletes})=>{
  await assert.rejects(downloadClassicOfflineArt(id),/OFFLINE_IMAGE_FAILED/);
  assert.ok(!writes.includes(urls[1]));assert.ok(!deletes.includes(urls[1]));assert.equal(saved.size,2);
 },{saved,matchError:urls[1]});
});
test("delete waits for an in-progress download in the same context",async()=>{
 let release,started;
 const gate=new Promise(resolve=>{release=resolve;});
 const beginning=new Promise(resolve=>{started=resolve;});
 await browser(async({saved,deletes})=>{
  const download=downloadClassicOfflineArt(id);
  await beginning;
  const deletion=clearClassicOfflineArt(id);
  await Promise.resolve();assert.equal(deletes.length,0);
  release();await download;await deletion;
  assert.equal(saved.size,0);assert.equal(await hasClassicOfflineArt(id),false);
 },{fetcher:async()=>{started();await gate;return png();}});
});
test("failed operation releases queue and Web Locks is used when available",async()=>{
 let fail=true;
 const requests=[];
 await browser(async()=>{
  await assert.rejects(downloadClassicOfflineArt(id),/OFFLINE_IMAGE_FAILED/);
  fail=false;assert.equal((await downloadClassicOfflineArt(id)).saved,8);
  assert.equal(await hasClassicOfflineArt(id),true);
  assert.deepEqual(requests,Array(3).fill("wondertale-offline-stories-v1:rapunzel"));
 },{fetcher:async()=>{if(fail)throw Error("offline");return png();},locks:{request:async(name,fn)=>{requests.push(name);return fn();}}});
});
