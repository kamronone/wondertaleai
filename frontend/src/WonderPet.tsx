import {nativeFeedback} from "./telegram_native";
import {useEffect,useRef,useState} from "react";
import {Apple,Heart,Gamepad2,Star} from "lucide-react";
import type {Lang} from "./i18n";
import {actions,parsePet,type Pet,type Action,type Accessory} from "./wonderpet_contract";
import "./wonderpet.css";
const copy={
 ru:{title:"Мой дракончик",level:"Уровень",feed:"Покормить",pet:"Погладить",play:"Поиграть",none:"Без украшений",scarf:"Шарф",crown:"Корона",star:"Звезда",closet:"Гардероб",hint:"Дракончик всегда рад тебе. Можно играть в любое время!",error:"Не удалось сохранить действие. Попробуйте снова.",happy:"Дракончик радуется!"},
 uz:{title:"Ajdarçam",level:"Daraja",feed:"Ovqat beriş",pet:"Erkalatiş",play:"Öynaş",none:"Bezaksiz",scarf:"Şarf",crown:"Toj",star:"Yulduz",closet:"Kiyimlar",hint:"Ajdarça sizni körganidan doim xursand. Istalgan payt öynang!",error:"Amalni saqlab bölmadi. Qayta urinib köring.",happy:"Ajdarça xursand!"},
 en:{title:"My little dragon",level:"Level",feed:"Feed",pet:"Pet",play:"Play",none:"No accessory",scarf:"Scarf",crown:"Crown",star:"Star",closet:"Wardrobe",hint:"Your dragon is always happy to see you. Play whenever you like!",error:"Unable to save action. Try again.",happy:"Your dragon is happy!"}
} as const;
const icons={feed:Apple,pet:Heart,play:Gamepad2};
const decor={none:"",scarf:"🧣",crown:"👑",star:"⭐"};
export default function WonderPet({api,session,lang}:{api:string;session:string;lang:Lang}){
 const t=copy[lang];
 const [data,setData]=useState<Pet|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(false),[reaction,setReaction]=useState(0);
 const active=useRef<AbortController|null>(null);
 const retry=useRef<{kind:Action;action_id:string}|null>(null);
 async function request(path="",method="GET",body?:unknown){
  if(active.current)return;
  const c=new AbortController();active.current=c;
  const timer=setTimeout(()=>c.abort(),10000);
  setBusy(true);setError(false);
  try{
   const res=await fetch(api+"/api/wonderpet"+path,{method,signal:c.signal,cache:"no-store",headers:{Authorization:"Bearer "+session,...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});
   if(!res.ok)throw Error("Rejected");
   const next=parsePet(await res.json());if(!next)throw Error("Invalid response");
   if(active.current===c&&!c.signal.aborted){
    setData(next);
    if(path==="/interact")window.dispatchEvent(new Event("wondertale:collection-refresh"));
    if(path==="/interact"){retry.current=null;setReaction(v=>v+1);nativeFeedback("light");}
   }
  }catch{if(active.current===c)setError(true);}
  finally{clearTimeout(timer);if(active.current===c){active.current=null;setBusy(false);}}
 }
 useEffect(()=>{void request();return()=>{active.current?.abort();active.current=null;};},[api,session]);
 const interact=(kind:Action)=>{
  if(!data||active.current)return;
  if(data.counts[kind]>=5&&!retry.current){setReaction(v=>v+1);nativeFeedback("light");return;}
  if(retry.current&&retry.current.kind!==kind)return;
  const action=retry.current??{kind,action_id:crypto.randomUUID()};
  retry.current=action;
  void request("/interact","POST",action);
 };
 const equip=(accessory:Accessory)=>void request("/accessory","PUT",{accessory});
 if(!data)return null;
 return <section className="wt-pet" aria-label={t.title}>
   <div className="wt-pet-top"><strong>{t.title}</strong><small>{t.level} {data.level}</small></div>
   <div className="wt-pet-stage">
    <div className="wt-pet-character" key={reaction} data-react={reaction>0}><img src="/images/create-dragon.png" alt={t.title} loading="lazy"/><span className={"wt-pet-accessory wt-pet-"+data.accessory} aria-hidden="true">{decor[data.accessory]}</span></div>
    {reaction>0&&<span className="wt-pet-heart" key={"heart"+reaction} aria-hidden="true">♥</span>}
   </div>
   <div className="wt-pet-xp"><Star size={15}/><progress max={15} value={data.xp} aria-label={t.level}/><small>{data.xp}/15</small></div>
   <div className="wt-pet-controls">{actions.map(kind=>{const Icon=icons[kind];return <button className="secondary-button" key={kind} type="button" disabled={busy||Boolean(retry.current&&retry.current.kind!==kind)} onClick={()=>interact(kind)}><Icon size={17}/>{t[kind]}</button>;})}</div>
   <p>{t.hint}</p>
   {reaction>0&&<p role="status">{t.happy}</p>}
   <strong>{t.closet}</strong>
   <div className="wt-pet-closet">{data.accessories.map(a=><button className="secondary-button" type="button" key={a.id} aria-pressed={data.accessory===a.id} disabled={busy||!a.unlocked} onClick={()=>equip(a.id)}><span aria-hidden="true">{decor[a.id]||"·"}</span>{t[a.id]}{!a.unlocked&&<small>{a.required_xp} XP</small>}</button>)}</div>
   {error&&<p role="alert">{t.error}</p>}
 </section>;
}
