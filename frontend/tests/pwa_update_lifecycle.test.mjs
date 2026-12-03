import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import {readFile,mkdtemp,mkdir,writeFile,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {stampWorker} from "../scripts/stamp-sw.mjs";
const source=await readFile(new URL("../public/sw.js",import.meta.url),"utf8");
function harness({fail=false,keys=[],entry="",failStudio=false}={}){
 const handlers={},deleted=[],opened=[],installed=[];
 let forced=0,claimed=0;
 const self={addEventListener(name,fn){handlers[name]=fn;},skipWaiting(){forced++;},clients:{claim(){claimed++;}}};
 const store={async addAll(paths){if(fail&&paths.some(p=>p.startsWith("/assets/")))throw Error("entry failed");if(failStudio&&paths.some(p=>p.includes("CartoonStudio-")))throw Error("studio failed");installed.push(...paths);},async match(path){return {text:async()=>path==="/index.html"?'<script src="/assets/index-abc.js"></script>':entry};},async add(){}};
 const caches={async open(name){opened.push(name);return store;},async keys(){return keys;},async delete(name){deleted.push(name);}};
 vm.runInNewContext(source,{self,caches,URL,Response});
 function dispatch(name){let p;handlers[name]({waitUntil(value){p=value;}});return p;}
 return {dispatch,deleted,opened,installed,forced:()=>forced,claimed:()=>claimed};
}
test("successful install does not force activation or delete any cache",async()=>{
 const h=harness();await h.dispatch("install");assert.deepEqual(h.opened,["wondertale-public-v25"]);assert.equal(h.forced(),0);assert.deepEqual(h.deleted,[]);
});
test("failed required asset leaves previous caches untouched",async()=>{
 const h=harness({fail:true});await assert.rejects(h.dispatch("install"),/entry failed/);assert.equal(h.forced(),0);assert.deepEqual(h.deleted,[]);
});
test("activation only removes recognized old public cache names",async()=>{
 const h=harness({keys:["wondertale-public-v23","wondertale-public-v25","wondertale-public-v25-"+"a".repeat(64),"wondertale-offline-stories-v1","wondertale-offline-films-v1","wondertale-private-future","other"]});await h.dispatch("activate");assert.deepEqual(h.deleted,["wondertale-public-v23","wondertale-public-v25-"+"a".repeat(64)]);assert.equal(h.claimed(),0);
});
test("identical builds stamp identically; changed public art or JS changes cache name",async()=>{
 const dir=await mkdtemp(join(tmpdir(),"wt-build-"));
 try{
  await mkdir(join(dir,"assets"));await writeFile(join(dir,"sw.js"),source);await writeFile(join(dir,"index.html"),"shell");await writeFile(join(dir,"assets","entry.js"),"first");await writeFile(join(dir,"cover.png"),"art");
  const first=await stampWorker(dir);assert.match(first,/^wondertale-public-v25-[a-f0-9]{64}$/);assert.equal(await stampWorker(dir),first);
  await writeFile(join(dir,"cover.png"),"new art");const second=await stampWorker(dir);assert.notEqual(second,first);
  await writeFile(join(dir,"assets","entry.js"),"second");assert.notEqual(await stampWorker(dir),second);
 }finally{await rm(dir,{recursive:true,force:true});}
});
test("invalid output fails closed before stamping",async()=>{
 const dir=await mkdtemp(join(tmpdir(),"wt-build-"));
 try{await writeFile(join(dir,"sw.js"),source);await assert.rejects(stampWorker(dir),/Missing built HTML/);await writeFile(join(dir,"index.html"),"shell");await writeFile(join(dir,"sw.js"),"invalid");await assert.rejects(stampWorker(dir),/exactly one/);}finally{await rm(dir,{recursive:true,force:true});}
});

test("offline shell installs lazy studio JS and CSS without preloading online admin panels",async()=>{
 const entry='["assets/CartoonStudio-abc.js","assets/CartoonStudio-xyz.css","assets/CartoonStudio-abc.js","assets/AiJobsPanel-abc.js","assets/PhotoPermissionsPanel-abc.css"]';
 const h=harness({entry});await h.dispatch("install");
 assert.equal(h.installed.filter(path=>path==="/assets/CartoonStudio-abc.js").length,1);
 assert.ok(h.installed.includes("/assets/CartoonStudio-xyz.css"));
 assert.ok(!h.installed.some(path=>/AiJobsPanel|PhotoPermissionsPanel/.test(path)));
 const broken=harness({entry,failStudio:true});await assert.rejects(broken.dispatch("install"),/studio failed/);
 assert.equal(broken.forced(),0);assert.deepEqual(broken.deleted,[]);
});


test("offline installation includes deferred story mini-games without fetching admin modules",async()=>{
 const entry='["assets/StoryMiniGames-abc123.js","assets/StoryMiniGames-xyz789.css","assets/StoryMiniGames-abc123.js","assets/AdminOverviewPanel-abc123.js"]';
 const h=harness({entry});await h.dispatch("install");
 assert.equal(h.installed.filter(path=>path==="/assets/StoryMiniGames-abc123.js").length,1);
 assert.ok(h.installed.includes("/assets/StoryMiniGames-xyz789.css"));
 assert.ok(!h.installed.some(path=>path.includes("AdminOverviewPanel")));
 assert.equal(h.forced(),0);
});
