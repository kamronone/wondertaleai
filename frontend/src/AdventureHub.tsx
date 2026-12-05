import React,{useEffect,useState} from "react";
import {BookOpen,Castle,Gift,Sparkles,Medal,UserRound} from "lucide-react";
import type {Lang} from "./i18n";
import {adventureIds,adventureLaunch,adventureTitle,enabledAdventures,type AdventureId} from "./adventure_navigation";
import {DeferredPanel} from "./DeferredPanel";
const Quests=React.lazy(()=>import("./FriendQuests"));
const Kingdom=React.lazy(()=>import("./MagicKingdom"));
const Gifts=React.lazy(()=>import("./WonderGift"));
const Collection=React.lazy(()=>import("./WonderCollection"));
const Tasks=React.lazy(()=>import("./WonderTasks"));
const copy={
 ru:{subtitle:"Выбери своё сказочное приключение",quests:"Квесты",kingdom:"Королевство",gifts:"Подарки",collection:"Герои",tasks:"Задания",login:"Войти в аккаунт",loginHint:"Войди, чтобы сохранить достижения и коллекцию.",switchHint:"Открывай разделы в любом порядке."},
 uz:{subtitle:"Öz ertak sarguzashtingizni tanlang",quests:"Kvestlar",kingdom:"Qirollik",gifts:"Sovğalar",collection:"Qahramonlar",tasks:"Vazifalar",login:"Akkauntga kiriş",loginHint:"Yutuqlar va kolleksiyani saqlaş uçun kiring.",switchHint:"Bölimlarni istalgan tartibda oçing."},
 en:{subtitle:"Choose your fairy tale adventure",quests:"Quests",kingdom:"Kingdom",gifts:"Gifts",collection:"Heroes",tasks:"Tasks",login:"Sign in",loginHint:"Sign in to save achievements and your collection.",switchHint:"Explore sections in any order."}
} as const;
const icons={quests:BookOpen,kingdom:Castle,gifts:Gift,collection:Sparkles,tasks:Medal};
export default function AdventureHub({api,session,lang,onAccount}:{api:string;session:string|null;lang:Lang;onAccount:()=>void}){
 const t=copy[lang];
 const ids=adventureIds.filter(id=>enabledAdventures[id]);
 const [selected,setSelected]=useState<AdventureId>(()=>adventureLaunch()??ids[0]??"quests");
 const [visited,setVisited]=useState<AdventureId[]>(()=>[adventureLaunch()??ids[0]??"quests"]);
 function select(id:AdventureId){setSelected(id);setVisited(old=>old.includes(id)?old:[...old,id]);}
 useEffect(()=>{
  const ready=()=>{const launch=adventureLaunch();if(launch)select(launch);};
  window.addEventListener("wondertale:telegram-ready",ready);
  return()=>window.removeEventListener("wondertale:telegram-ready",ready);
 },[]);
 const props={api,lang,embedded:true};
 return <section className="wt-adventure" aria-label={adventureTitle[lang]}>
  <header className="wt-adventure-hero"><div><h1>{adventureTitle[lang]}</h1><p>{t.subtitle}</p></div><img src="/images/library-magic-castle.png" alt="" loading="lazy"/></header>
  <nav className="wt-adventure-nav" aria-label={adventureTitle[lang]}>{ids.map(id=>{const Icon=icons[id];return <button key={id} type="button" aria-pressed={selected===id} onClick={()=>select(id)}><Icon size={20}/><span>{t[id]}</span></button>;})}</nav>
  {ids.filter(id=>visited.includes(id)).map(id=><div key={id} hidden={selected!==id} className="wt-adventure-panel">
   <DeferredPanel lang={lang}>
    {id==="quests"?<Quests {...props} visible={selected===id} session={session} onAccount={onAccount}/>:id==="gifts"?<Gifts {...props} visible={selected===id} session={session} onAccount={onAccount}/>:session?id==="kingdom"?<Kingdom {...props} visible={selected===id} session={session}/>:id==="collection"?<Collection {...props} visible={selected===id} session={session}/>:<Tasks {...props} visible={selected===id} session={session}/>:<div className="wt-adventure-login"><UserRound size={24}/><p>{t.loginHint}</p><button type="button" className="primary-button" onClick={onAccount}>{t.login}</button></div>}
   </DeferredPanel>
  </div>)}
 </section>;
}
