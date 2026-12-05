import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
import {optimizeGif} from "../scripts/optimize-built-gif.mjs";
const header=Buffer.from("47494638396101000100800000000000ffffff","hex");
const control=Buffer.from("21f904010a000000","hex");
const descriptor=Buffer.from("2c00000000010001000002","hex");
// LZW clear, one pixel and end codes. Split the compressed data deliberately.
const split=Buffer.from([1,0x44,1,0x01,0]);
const packed=Buffer.from([2,0x44,0x01,0]);
const trailer=Buffer.from([0x3b]);
const original=Buffer.concat([header,control,descriptor,split,control,descriptor,split,trailer]);
const expected=Buffer.concat([header,control,descriptor,packed,control,descriptor,packed,trailer]);
test("GIF optimizer preserves image data and frame controls exactly",()=>{
 const result=optimizeGif(original);
 assert.deepEqual(result,expected);
 assert.equal(result.length,original.length-2);
 assert.deepEqual(optimizeGif(result),result);
});
test("truncated, invalid and trailing GIF data are untouched",()=>{
 for(const input of [Buffer.from("invalid"),original.subarray(0,-1),Buffer.concat([original,trailer])])assert.equal(optimizeGif(input),input);
});
test("Vite config parses before a full production build",()=>{
 const config=readFileSync(new URL("../vite.config.ts",import.meta.url),"utf8");
 assert.doesNotThrow(()=>transformSync(config,{loader:"ts",format:"esm"}));
});
