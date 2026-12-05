import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
const studio=read("../src/CartoonStudio.tsx");
const css=read("../src/cartoon-studio.css");
const editor=read("../src/cartoon-scene-editor.css");
test("export is a labeled section with visible estimate and progress",()=>{
 assert.ok(studio.includes('<section className="cartoon-export" aria-label={t.save}>'));
 assert.ok(studio.includes('aria-label={settings.estimated+": "+totalLabel}'));
 assert.ok(studio.includes('<span aria-hidden="true">{progress}%</span>'));
});
test("export uses responsive columns and touchable controls",()=>{
 assert.ok(css.includes(".cartoon-export-options{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))"));
 assert.ok(css.includes("@media(max-width:360px){.cartoon-export-options{grid-template-columns:minmax(0,1fr)}}"));
 assert.ok(css.includes(".cartoon-studio .cartoon-export-action{justify-self:stretch;min-height:44px"));
 assert.ok(editor.includes(".cartoon-studio .wt-scene-row .icon-button{width:44px;height:44px;min-width:44px;min-height:44px}"));
});
test("result preview and download stay in the same compact section",()=>{
 assert.ok(studio.includes('className="cartoon-export-result"'));
 assert.ok(studio.includes('download={"ertakcha-story."+result.ext}'));
 assert.ok(css.includes(".cartoon-export-result video{display:block;width:100%"));
});
