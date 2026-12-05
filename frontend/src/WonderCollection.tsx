import {useEffect,useRef,useState} from "react";
import {Sparkles,Lock,ChevronDown,CheckCircle2} from "lucide-react";
import type {Lang} from "./i18n";
import {parseCollection,type Collection,type CardId} from "./wondercollection_contract";
import "./wondercollection.css";
const copy={
 ru:{title:"Мои персонажи",subtitle:"Коллекция сказочных друзей",fox:"Лисёнок",knight:"Рыцарь",princess:"Принцесса",dragon:"Дракончик",fairy:"Фея",unicorn:"Единорог",foxHint:"Пройди первый квест",knightHint:"Набери 5 баллов в сказке",princessHint:"Набери 10 баллов в сказке",dragonHint:"Открой дракончика в королевстве",fairyHint:"Получи волшебный подарок",unicornHint:"Развивай дракончика до 15 XP",owned:"Открыт",note:"Без случайных наград и покупок. Коллекция отражает текущие достижения.",error:"Коллекция временно недоступна."},
 uz:{title:"Qahramonlarim",subtitle:"Ertak döstlari kolleksiyasi",fox:"Tulkiça",knight:"Ritsar",princess:"Malika",dragon:"Ajdarça",fairy:"Pari",unicorn:"Sehrli ot",foxHint:"Birinçi kvestni yakunlang",knightHint:"Ertakda 5 ball oling",princessHint:"Ertakda 10 ball oling",dragonHint:"Qirollikda ajdarçani oçing",fairyHint:"Sehrli sovğa oling",unicornHint:"Ajdarçani 15 XP ga yetkazing",owned:"Oçilgan",note:"Tasodifiy mukofotlar va xaridlar yöq. Kolleksiya joriy yutuqlarni körsatadi.",error:"Kolleksiya vaqtinça mavjud emas."},
 en:{title:"My characters",subtitle:"A collection of fairy tale friends",fox:"Little fox",knight:"Knight",princess:"Princess",dragon:"Little dragon",fairy:"Fairy",unicorn:"Unicorn",foxHint:"Complete your first quest",knightHint:"Score 5 points in a story",princessHint:"Score 10 points in a story",dragonHint:"Unlock your kingdom dragon",fairyHint:"Receive a magic gift",unicornHint:"Raise your dragon to 15 XP",owned:"Unlocked",note:"No random rewards or purchases. Your collection reflects current achievements.",error:"Collection is temporarily unavailable."}
} as const;
const art:Record<CardId,string>={fox:"/images/create-fox.png",dragon:"/images/create-dragon.png",knight:"🛡️",princess:"👸",fairy:"🧚",unicorn:"🦄"};
export default function WonderCollection({api,session,lang,embedded=false}:{api:string;session:string;lang:Lang;embedded?:boolean}){
 const t=copy[lang], [open,setOpen]=useState(embedded),[data,setData]=useState<Collection|null>(null),[error,setError]=useState(false);
 const active=useRef<AbortController|null>(null);
 async function refresh(){
  active.current?.abort();
  const c=new AbortController();active.current=c;
  const timer=setTimeout(()=>c.abort(),10000);
  setError(false);
  try{
   const res=await fetch(api+"/api/wondercollection",{headers:{Authorization:"Bearer "+session},signal:c.signal,cache:"no-store"});
   if(!res.ok)throw Error("Unavailable");
   const next=parseCollection(await res.json());
   if(!next)throw Error("Invalid collection");
   if(active.current===c&&!c.signal.aborted)setData(next);
  }catch{if(active.current===c)setError(true);}
  finally{clearTimeout(timer);if(active.current===c)active.current=null;}
 }
 useEffect(()=>{
  const update=()=>void refresh();
  update();
  for(const event of ["focus","wondertale:collection-refresh","wondertale:kingdom-refresh"])window.addEventListener(event,update);
  return ()=>{active.current?.abort();active.current=null;for(const event of ["focus","wondertale:collection-refresh","wondertale:kingdom-refresh"])window.removeEventListener(event,update);};
 },[api,session]);
 if(!data)return embedded?<p role="status">{error?t.error:(({ru:"Загрузка…",uz:"Yuklanmoqda…",en:"Loading…"} as const)[lang])}</p>:null;
 return <section className="wt-collection" aria-label={t.title}>
  <button type="button" className="wt-collection-heading" aria-expanded={open} disabled={embedded} onClick={()=>{setOpen(v=>!v);if(!open)void refresh();}}>
   <span className="wt-collection-icon"><Sparkles size={21}/></span><span><strong>{t.title}</strong><small>{t.subtitle}</small></span><strong>{data.unlocked}/{data.total}</strong><ChevronDown size={17}/>
  </button>
  {open&&<div className="wt-collection-body">
   <progress max={data.total} value={data.unlocked} aria-label={t.title}/>
   <div className="wt-collection-grid">{data.cards.map(card=>{
    const image=art[card.id];
    return <article key={card.id} data-unlocked={card.unlocked}>
     <div className="wt-collection-art">{image.startsWith("/")?<img src={image} loading="lazy" alt=""/>:<span aria-hidden="true">{image}</span>}
      <span className="wt-collection-lock">{card.unlocked?<CheckCircle2 size={17}/>:<Lock size={17}/>}</span>
     </div>
     <strong>{t[card.id]}</strong><small>{card.unlocked?t.owned:t[card.id+"Hint" as keyof typeof t]}</small>
     {!card.unlocked&&<small>{card.progress}/{card.required}</small>}
    </article>;
   })}</div>
   <p>{t.note}</p>{error&&<p role="alert">{t.error}</p>}
  </div>}
 </section>;
}
