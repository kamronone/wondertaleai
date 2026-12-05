import {useEffect,useRef,useState} from "react";
import {Castle,Star,Lock,CheckCircle2,ChevronDown} from "lucide-react";
import type {Lang} from "./i18n";
import {parseKingdom,type Kingdom,type ItemId} from "./kingdom_contract";
import "./magic-kingdom.css";
import WonderPet from "./WonderPet";

const copy={
 ru:{title:"Моё королевство",subtitle:"Зарабатывай звёзды и украшай замок",stars:"Звёзды",garden:"Волшебный сад",fountain:"Фонтан желаний",dragon:"Маленький дракон",owned:"Открыто",unlock:"Открыть",hint:"Звёзды начисляются за улучшение лучшего результата каждой сказки.",error:"Не удалось обновить королевство. Проверьте подключение.",loading:"Загрузка…"},
 uz:{title:"Sehrli qirolligim",subtitle:"Yulduz yiğing va qasrni bezang",stars:"Yulduzlar",garden:"Sehrli boğ",fountain:"Tilaklar favvorasi",dragon:"Kiçik ajdar",owned:"Oçilgan",unlock:"Oçiş",hint:"Har bir ertakdagi eng yaxşi natijangiz yaxşilanganda yulduz olasiz.",error:"Qirollikni yangilab bölmadi. Internetni tekşiring.",loading:"Yuklanmoqda…"},
 en:{title:"My kingdom",subtitle:"Earn stars and decorate your castle",stars:"Stars",garden:"Magic garden",fountain:"Wishing fountain",dragon:"Little dragon",owned:"Unlocked",unlock:"Unlock",hint:"Earn stars by improving your best score for each story.",error:"Unable to update the kingdom. Check your connection.",loading:"Loading…"}
} as const;
const art={garden:"🌷",fountain:"⛲",dragon:"🐉"} as const;
export default function MagicKingdom({api,session,lang,embedded=false}:{api:string;session:string;lang:Lang;embedded?:boolean}){
 const t=copy[lang];
 const [data,setData]=useState<Kingdom|null>(null),[open,setOpen]=useState(embedded),[busy,setBusy]=useState(false),[error,setError]=useState(false);
 const active=useRef<AbortController|null>(null);
 const generation=useRef(0);
 async function request(item?:ItemId){
  if(active.current)return;
  const c=new AbortController();active.current=c;const id=++generation.current;
  const timer=setTimeout(()=>c.abort(),10000);
  if(item)setBusy(true);
  setError(false);
  try{
   const res=await fetch(api+"/api/kingdom"+(item?"/items/"+item:""),{method:item?"POST":"GET",headers:{Authorization:"Bearer "+session},signal:c.signal,cache:"no-store"});
   if(!res.ok)throw Error("Request failed");
   const next=parseKingdom(await res.json());if(!next)throw Error("Invalid kingdom");
   if(id===generation.current&&!c.signal.aborted)setData(next);
  }catch{if(id===generation.current)setError(true);}
  finally{clearTimeout(timer);if(active.current===c){active.current=null;setBusy(false);}}
 }
 useEffect(()=>{
  const refresh=()=>{void request();};
  refresh();
  window.addEventListener("wondertale:kingdom-refresh",refresh);
  window.addEventListener("focus",refresh);
  return ()=>{generation.current++;active.current?.abort();active.current=null;window.removeEventListener("wondertale:kingdom-refresh",refresh);window.removeEventListener("focus",refresh);};
 },[api,session]);
 if(!data)return embedded?<p role="status">{error?t.error:(t.loading)}</p>:null;
 return <section className="wt-kingdom" aria-label={t.title}>
  <button type="button" className="wt-kingdom-heading" aria-expanded={open} disabled={embedded} onClick={()=>{setOpen(v=>!v);void request();}}>
   <span className="wt-kingdom-icon"><Castle size={21}/></span><span><strong>{t.title}</strong><small>{t.subtitle}</small></span><span className="wt-kingdom-balance"><Star size={16} fill="currentColor"/>{data.balance}</span><ChevronDown size={16}/>
  </button>
  {open&&<div className="wt-kingdom-body">
   <div className="wt-kingdom-scene">
    <img className="wt-kingdom-castle" src="/images/library-magic-castle.png" alt="" loading="lazy" decoding="async"/>
    {data.items.some(i=>i.id==="garden"&&i.unlocked)&&<span className="wt-kingdom-garden" aria-label={t.garden}>🌷🌼🌷</span>}
    {data.items.some(i=>i.id==="fountain"&&i.unlocked)&&<span className="wt-kingdom-fountain" aria-label={t.fountain}>⛲</span>}
    {data.items.some(i=>i.id==="dragon"&&i.unlocked)&&<img className="wt-kingdom-dragon" src="/images/create-dragon.png" alt={t.dragon} loading="lazy"/>}
   </div>
   {import.meta.env.VITE_ENABLE_WONDERPET==="true"&&data.items.some(i=>i.id==="dragon"&&i.unlocked)&&<WonderPet api={api} session={session} lang={lang}/>}
   <p>{t.hint}</p>
   <div className="wt-kingdom-items">{data.items.map(i=><article key={i.id}>
    <span className="wt-kingdom-item-art" aria-hidden="true">{art[i.id]}</span><strong>{t[i.id]}</strong>
    <button type="button" className="secondary-button" disabled={busy||i.unlocked||data.balance<i.cost} onClick={()=>void request(i.id)}>
     {i.unlocked?<><CheckCircle2 size={15}/>{t.owned}</>:<>{data.balance<i.cost?<Lock size={14}/>:null}<Star size={14}/>{i.cost}</>}
    </button>
   </article>)}</div>
   {busy&&<small role="status">{t.loading}</small>}{error&&<p role="alert">{t.error}</p>}
  </div>}
 </section>;
}
