import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
const main=read("../src/main.tsx");
const panel=read("../src/DeferredPanel.tsx");
test("administrative code uses deferred module imports",()=>{
 for(const name of ["AdminOverviewPanel","BillingDashboard","BillingSandboxPanel"]){
   assert.ok(main.includes('React.lazy(()=>import("./'+name+'"))'));
   assert.ok(!main.includes('from "./'+name+'"'));
 }
});
test("administrative guards and session isolation remain in place",()=>{
 assert.ok(main.includes('VITE_ENABLE_ADMIN_OVERVIEW==="true"&&privateToken&&API&&<DeferredPanel key={privateToken} lang={lang}><AdminOverviewPanel'));
 assert.ok(main.includes('plansOpen&&import.meta.env.DEV && import.meta.env.VITE_ENABLE_ANALYTICS_LOCAL_SANDBOX==="true" && <DeferredPanel'));
 assert.ok(main.includes('<main className="admin-page"><DeferredPanel lang={getSavedLanguage()}><BillingDashboardDemo api="" token="" demo/>'));
});
test("offline reading and legal text remain synchronous",()=>{
 assert.ok(main.includes('from "./LegalCenter"'));
 assert.ok(main.includes('from "./demo"'));
 assert.ok(main.includes('from "./classic_page_art"'));
});
test("deferred panels have local loading and error states",()=>{
 assert.ok(panel.includes("getDerivedStateFromError"));
 assert.ok(panel.includes('role="alert"'));
 assert.ok(panel.includes('role="status"'));
 assert.ok(panel.includes("<React.Suspense"));
 assert.ok(!panel.includes("location.reload"));
});

test("pricing is loaded only when the plans disclosure is opened",()=>{
 assert.ok(main.includes('React.lazy(()=>import("./PricingPlans").then(module=>({default:module.PricingPlans})))'));
 assert.ok(!main.includes('from "./PricingPlans"'));
 assert.ok(main.includes('open={plansOpen} onToggle={event=>setPlansOpen(event.currentTarget.open)}'));
 assert.ok(main.includes('{plansOpen&&<DeferredPanel key={privateToken??"guest"} lang={lang}><PricingPlans'));
 assert.ok(main.includes('if(tab!=="account")setPlansOpen(false)'));
});

test("online account and developer-only panels are deferred with session-scoped boundaries",()=>{
 for(const name of ["AiJobsPanel","PhotoPermissionsPanel","CartoonReviewPanel","PersonalBookStatus"]){
  assert.ok(main.includes('React.lazy(()=>import("./'+name+'")'));
  assert.ok(!main.includes('from "./'+name+'"'));
  assert.ok(main.includes('<DeferredPanel key={privateToken} lang={lang}><'+name+' api={API} session={privateToken}'));
 }
 assert.ok(main.includes('import.meta.env.DEV&&import.meta.env.VITE_ENABLE_DEV_CARTOON_REVIEW==="true"'));
 assert.ok(main.includes('import.meta.env.DEV&&import.meta.env.VITE_ENABLE_PERSONAL_BOOK_STATUS==="true"'));
 assert.ok(main.includes('from "./PrivateReaderIllustration"'));
 assert.ok(main.includes('from "./BookIllustrationOverview"'));
});

test("online-only panels own their styles instead of growing the initial CSS bundle",()=>{
 for(const [component,css] of [["AiJobsPanel","ai-jobs.css"],["PhotoPermissionsPanel","photo-permissions.css"]]){
  assert.ok(!main.includes('import "./'+css+'"'));
  assert.ok(read("../src/"+component+".tsx").includes('import "./'+css+'"'));
  assert.ok(main.includes('React.lazy(()=>import("./'+component+'")'));
 }
});


test("reader mini-games load on demand with a local suspense boundary",()=>{
 assert.ok(main.includes('React.lazy(()=>import("./StoryMiniGames"))'));
 assert.ok(!main.includes('from "./StoryMiniGames"'));
 assert.ok(main.includes('readerEndActivity==="game"&&<DeferredPanel'));
 assert.ok(main.includes('<StoryMiniGames pages={active.pages} lang={lang} storyLang={active.language||lang}/>'));
});


test("cartoon studio styles load with the deferred studio and stay in the offline activity cache",()=>{
 const studio=read("../src/CartoonStudio.tsx");
 const sw=read("../public/sw.js");
 assert.ok(!main.includes('import "./cartoon-studio.css"'));
 assert.ok(studio.includes('import "./cartoon-studio.css"'));
 assert.ok(main.includes('React.lazy(()=>import("./CartoonStudio"))'));
 assert.ok(sw.includes('(?:CartoonStudio|StoryMiniGames)-'));
 assert.ok(sw.includes('if (activityAssets.length) await cache.addAll(activityAssets.map(name => "/assets/" + name))'));
});
