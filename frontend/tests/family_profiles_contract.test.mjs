import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/family_profiles_contract.ts"),{loader:"ts",format:"esm"});
const {parseFamilyProfiles}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const child={id:"a1234567-1234-1234-1234-123456789abc",nickname:"Ali",age:6,created_at:"2026-11-30T00:00:00Z"};
test("valid profiles retain only expected fields",()=>{
 assert.deepEqual(parseFamilyProfiles([{...child,unexpected:"private"}]),[child]);
 assert.deepEqual(parseFamilyProfiles([]),[]);
});
test("invalid records fail the whole response rather than silently disappearing",()=>{
 for(const invalid of [null,{...child,id:"bad"},{...child,nickname:" "},{...child,age:6.5},{...child,age:15},{...child,created_at:null}]){
  assert.throws(()=>parseFamilyProfiles([child,invalid]),/Invalid child/);
 }
 assert.throws(()=>parseFamilyProfiles([child,child]),/Invalid child/);
 assert.throws(()=>parseFamilyProfiles(Array(6).fill(child)),/Invalid child/);
});
test("mutations share a cancellable request and reject redirects",()=>{
 const source=read("../src/FamilyProfiles.tsx");
 assert.ok(source.includes("mutation.current?.abort()"));
 assert.ok(source.includes("if(mutation.current||busy"));
 assert.ok(source.includes("parseFamilyProfiles(rows)"));
 assert.equal((source.match(/redirect:"error",credentials:"omit"/g)||[]).length,3);
});
