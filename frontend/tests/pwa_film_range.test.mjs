import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";
const source=readFileSync(new URL("../public/sw.js",import.meta.url),"utf8");
const origin="https://wondertale.example", video="/cartoons/three-pigs/film-ru.mp4", caption="/cartoons/three-pigs/ru.vtt";
function film(options={}){return new Response("0123456789",{status:200,headers:{"Content-Type":"video/mp4"},...options});}
function harness(saved=film(),failure){
 const listeners={},calls=[];
 const network=new Response("network");
 const self={location:{origin},addEventListener(name,fn){listeners[name]=fn;}};
 const caches={async open(name){assert.equal(name,"wondertale-offline-films-v1");if(failure==="open")throw Error("storage");return {async match(){if(failure==="match")throw Error("storage");return saved;}};}};
 vm.runInNewContext(source,{self,caches,URL,Response,fetch:async()=>{calls.push("network");return network;}});
 return {network,calls,dispatch(path=video,headers={},cache="default"){
  let result;listeners.fetch({request:{method:"GET",mode:"cors",url:origin+path,headers:new Headers(headers),cache},respondWith(p){result=p;}});return result;
 }};
}
for(const [range,expected,contentRange] of [["bytes=2-4","234","bytes 2-4/10"],["bytes=8-","89","bytes 8-9/10"],["bytes=-3","789","bytes 7-9/10"],["bytes=8-100","89","bytes 8-9/10"]])test(range,async()=>{
 const h=harness();const r=await h.dispatch(video,{Range:range});assert.equal(r.status,206);assert.equal(r.headers.get("Content-Range"),contentRange);assert.equal(r.headers.get("Content-Length"),String(expected.length));assert.equal(await r.text(),expected);assert.equal(h.calls.length,0);
});
for(const range of ["bytes=-0","bytes=10-","bytes=6-2","bytes=0-1,3-4","bytes=0-99999999999999999"])test("invalid "+range,async()=>{
 const r=await harness().dispatch(video,{Range:range});assert.equal(r.status,416);assert.equal(r.headers.get("Content-Range"),"bytes */10");
});
test("full film and subtitle responses retain their original content type",async()=>{
 const h=harness();assert.equal(await (await h.dispatch()).text(),"0123456789");
 const subs=harness(new Response("WEBVTT",{headers:{"Content-Type":"text/vtt"}}));assert.equal(await (await subs.dispatch(caption)).text(),"WEBVTT");assert.equal(await subs.dispatch(caption,{Range:"bytes=0-1"}),subs.network);
});
test("query, conditional range and explicit refresh bypass saved film",async()=>{
 const h=harness();assert.equal(await h.dispatch(video+"?v=2"),h.network);assert.equal(await h.dispatch(video,{Range:"bytes=0-1","If-Range":"etag"}),h.network);assert.equal(await h.dispatch(video,{},"reload"),h.network);assert.equal(await h.dispatch(video,{},"no-store"),h.network);
});
for(const [label,saved] of [["wrong type",film({headers:{"Content-Type":"text/html"}})],["partial",film({status:206})],["private",film({headers:{"Content-Type":"video/mp4","Cache-Control":"private"}})],["no-store",film({headers:{"Content-Type":"video/mp4","Cache-Control":"no-store"}})]])test(label+" saved response bypassed",async()=>{const h=harness(saved);assert.equal(await h.dispatch(),h.network);});
for(const failure of ["open","match"])test("storage "+failure+" failure falls back to network",async()=>{const h=harness(film(),failure);assert.equal(await h.dispatch(),h.network);});
