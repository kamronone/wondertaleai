import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const {code}=transformSync(readFileSync(new URL("../src/family_time_clock.ts",import.meta.url),"utf8"),{loader:"ts",format:"esm"});
const {remainingLeaseMs,nextLeaseRetryMs,leaseStillValid}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
test('lease subtracts round trip and safety margin',()=>{
 assert.equal(remainingLeaseMs(30,500),29250);
 assert.equal(remainingLeaseMs(1,900),0);
 assert.equal(remainingLeaseMs(31,0),0);
 assert.equal(remainingLeaseMs(30,NaN),0);
});
test('early renewal retries quickly without declaring exhaustion for 30s',()=>{
 assert.equal(nextLeaseRetryMs(870,3600),1000);
 assert.equal(nextLeaseRetryMs(0,3600),30000);
 assert.equal(nextLeaseRetryMs(0,1),1000);
});

test('both clocks enforce expiration, including device sleep',()=>{
 assert.equal(leaseStillValid(30000,130000,1000,101000),true);
 assert.equal(leaseStillValid(30000,130000,30000,101000),false);
 assert.equal(leaseStillValid(30000,130000,1000,130000),false);
 assert.equal(leaseStillValid(30000,130000,NaN,101000),false);
 assert.equal(leaseStillValid(30000,130000,1000,Infinity),false);
});
