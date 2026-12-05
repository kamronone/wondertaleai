import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {transformSync} from "esbuild";
const read=p=>readFileSync(new URL(p,import.meta.url),"utf8");
const {code}=transformSync(read("../src/cartoon_review.ts"),{loader:"ts",format:"esm"});
const {parseCartoonReview}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const v={id:"11111111-1111-4111-8111-111111111111",book_id:"22222222-2222-4222-8222-222222222222",style:"storybook",clip_seconds:6,scene_count:8,duration_seconds:48,status:"pending_review",generation_started:false,budget_reserved:false,reserved_micro_usd:null,video_available:false,estimated_micro_usd:480000,estimate_limit_micro_usd:500000,estimate_state:"within_limit"};
test("review estimates are not charges or videos",()=>{
 assert.equal(parseCartoonReview(v).estimated_micro_usd,480000);
 assert.throws(()=>parseCartoonReview({...v,budget_reserved:true}));
 assert.equal(parseCartoonReview({...v,budget_reserved:true,reserved_micro_usd:480000}).reserved_micro_usd,480000);
 assert.throws(()=>parseCartoonReview({...v,estimate_state:"exceeds_limit"}));
 assert.throws(()=>parseCartoonReview({...v,duration_seconds:42}));
});
test("review interface is local and explicitly gated",()=>{
 assert.match(read("../src/main.tsx"),/import.meta.env.DEV&&import.meta.env.VITE_ENABLE_DEV_CARTOON_REVIEW==="true"/);
 assert.match(read("../src/CartoonReviewPanel.tsx"),/redirect:"error" as const,credentials:"omit" as const/);
});


test("local film playback checks origin, bounded stream, signature and expiry before creating a blob URL",()=>{
 const s=read("../src/CartoonFilmLibrary.tsx");
 assert.match(s,/url\.pathname!=="\/"\|\|url\.search\|\|url\.hash/);
 assert.match(s,/total>MAX_BYTES\|\|total>film\.byte_count/);
 assert.match(s,/if\(!complete\)void reader\.cancel\(\)/);
 assert.match(s,/header\[4\]!==102\|\|header\[5\]!==116\|\|header\[6\]!==121\|\|header\[7\]!==112/);
 assert.match(s,/if\(current\.current!==c\|\|document\.hidden\|\|film\.expires_at<=Date\.now\(\)\/1000\)return;/);
 assert.match(s,/result\.filter\(f=>f\.expires_at>Date\.now\(\)\/1000\)/);
});
