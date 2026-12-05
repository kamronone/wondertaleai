import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const source=readFileSync(new URL("../src/child_reading_progress.ts",import.meta.url),"utf8");
const {code}=transformSync(source,{loader:"ts",format:"esm"});
const {readingSelection}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const rows=[{id:"child",nickname:"Ali",books:[{book_id:"book",page:4,page_count:8}]}];
const books=[{id:"book",pages:Array(8).fill(null)}];
test("fresh snapshot restores confirmed page",()=>{
 assert.deepEqual(readingSelection(rows,books,"child","book"),{child:"child",book:"book",page:4});
});
test("deleted child and missing book clear selection",()=>{
 assert.deepEqual(readingSelection([],books,"child","book"),{child:"",book:"",page:1});
 assert.deepEqual(readingSelection(rows,[],"child","book"),{child:"child",book:"",page:1});
});
test("changed page count resets incompatible bookmark",()=>{
 assert.deepEqual(readingSelection(rows,[{id:"book",pages:[1,2]}],"child","book"),{child:"child",book:"book",page:1});
});
test("removed bookmark resets page to one",()=>{
 assert.deepEqual(readingSelection([{...rows[0],books:[]}],books,"child","book"),{child:"child",book:"book",page:1});
});
