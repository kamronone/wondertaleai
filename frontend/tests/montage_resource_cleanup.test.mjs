import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const source=readFileSync(new URL("../src/CartoonStudio.tsx",import.meta.url),"utf8");
const montage=source.slice(source.indexOf("async function recordLocalMontage"),source.indexOf("async function recordLocalMontage")+14000);
test("all allocated frames are tracked before drawing and decoded image references released",()=>{
 assert.ok(montage.indexOf("frames.push(frame)")<montage.indexOf("frameCtx.drawImage(image"));
 assert.ok(montage.includes('finally{image.removeAttribute("src");}'));
});
test("previous frames are retained through crossfade and released after scene drawing stops",()=>{
 assert.ok(montage.includes("ctx.drawImage(frames[i-1],0,0)"));
 assert.match(montage,/finally\{window.clearInterval\(refresh\);stopSceneNarration\?\.\(\);\}\s+sceneBuffers.delete\(scene.number\);\s+if\(i>0\)\{frames\[i-1\].width=0;frames\[i-1\].height=0;\}/);
});
test("cleanup detaches recorder callbacks and clears retained media on every exit",()=>{
 assert.ok(montage.includes("recorder.ondataavailable=null;recorder.onerror=null;recorder.onstop=null;"));
 assert.ok(montage.includes("buffer?.discard()"));
 assert.ok(montage.includes("sceneBuffers.clear();narrationBuffer=null"));
 assert.ok(montage.includes("frames.length=0;canvas.width=0;canvas.height=0"));
 assert.ok(montage.includes("stream.getTracks().forEach(track=>track.stop())"));
});
