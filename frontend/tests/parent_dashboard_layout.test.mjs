import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const read=p=>readFileSync(new URL("../src/"+p,import.meta.url),"utf8");
test("parent sections use consistent disclosure headers",()=>{
 for(const path of ["FamilyProfiles.tsx","ChildReadingPanel.tsx","FamilyTimeLimit.tsx","ParentPinPanel.tsx"]){
  const source=read(path);
  assert.ok(source.includes("parent-dashboard-icon"));
  assert.ok(source.includes("parent-dashboard-title"));
  assert.ok(source.includes("parent-dashboard-chevron"));
 }
});
test("family profiles retain authenticated actions inside the compact disclosure",()=>{
 const source=read("FamilyProfiles.tsx");
 assert.ok(source.includes('className="parent-dashboard family-profile-disclosure"'));
 assert.ok(source.includes('className="family-profile-form" onSubmit={add}'));
 assert.ok(source.includes("onClick={()=>void remove(child)}"));
 assert.ok(source.includes("children.length<5"));
});
test("shared parent controls remain touch-friendly on narrow screens",()=>{
 const css=read("parent-dashboard.css");
 assert.ok(css.includes("min-height:44px;height:auto"));
 assert.ok(css.includes(".family-profile-form>button{grid-column:1/-1}"));
 assert.ok(css.includes("@media(max-width:360px){.family-profile-form{grid-template-columns:minmax(0,1fr)}}"));
});
