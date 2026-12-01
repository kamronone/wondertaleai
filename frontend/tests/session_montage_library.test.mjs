import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transform} from "esbuild";
const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
const source=read("../src/SessionMontageLibrary.tsx");
const pure=source.slice(source.indexOf("export type SessionMontage"),source.indexOf("export const montageLibraryCopy"));
const {code}=await transform("const MAX_MONTAGE_BYTES=64*1024*1024;\n"+pure,{loader:"ts",format:"esm"});
const {addSessionMontage,montageFileInfo}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const item=(id,blob=new Blob(["abc"],{type:"video/mp4"}))=>({id,title:"Story",blob});
test("session library has at most three distinct films",()=>{
 let films=[];
 for(const id of ["1","2","3"])films=addSessionMontage(films,item(id));
 assert.equal(films.length,3);
 assert.equal(addSessionMontage(films,item("4")),films);
});
test("duplicate, empty and non-video assets are rejected",()=>{
 const first=item("1"),films=addSessionMontage([],first);
 for(const candidate of [item("1"),item("2",first.blob),item("3",new Blob([],{type:"video/mp4"})),item("4",new Blob(["x"],{type:"text/plain"}))])
  assert.equal(addSessionMontage(films,candidate),films);
});
test("session video URLs are released and no persistence is introduced",()=>{
 assert.match(source,/return \(\)=>URL\.revokeObjectURL\(objectUrl\)/);
 assert.doesNotMatch(source,/fetch\(|localStorage|sessionStorage|indexedDB/);
 const studio=read("../src/CartoonStudio.tsx");
 assert.match(studio,/setSessionFilms\(previous=>addSessionMontage\(previous,item\)\)/);
 assert.match(studio,/previous\.filter\(film=>film\.id!==filmId\)/);
});


test("local film metadata includes size and type without exposing story names",()=>{
 assert.equal(montageFileInfo(new Blob([new Uint8Array(1048576)],{type:"video/mp4"}),"en"),"MP4 · 1.0 MiB");
 assert.match(montageFileInfo(new Blob(["x"],{type:"video/webm"}),"ru"),/^WebM · /);
 assert.ok(source.includes("Number.isFinite(seconds)&&seconds>0"));
 assert.ok(source.includes("selected===item.id?t.close:t.watch"));
});
