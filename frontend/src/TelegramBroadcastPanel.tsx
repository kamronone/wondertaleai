import {useEffect,useRef,useState} from "react";
import type {Lang} from "./i18n";
type Audience="all"|"uz"|"ru"|"en";
type Campaign={id:string;audience:Audience;created_at:number;cancelled:boolean;total:number;sent:number;queued:number;uncertain:number;claimed:number};
const copy={
 ru:{title:"Рассылки",all:"Все подписчики",audience:"Получатели",text:"Сообщение",count:"Получателей",confirm:"Подтверждаю постановку кампании в очередь",queue:"Создать кампанию",history:"История",cancel:"Отменить очередь",sent:"Отправлено",queued:"В очереди",uncertain:"Не подтверждено",claimed:"В обработке",cancelled:"Отменено",note:"Только отдельные подписчики новостей. Отправка требует отдельного запуска обработчика.",error:"Запрос не выполнен. Проверьте число получателей и лимит."},
 uz:{title:"Ommaviy xabarlar",all:"Barça obunaçilarga",audience:"Oluvçilar",text:"Xabar",count:"Oluvçilar",confirm:"Kampaniyani navbatga qöyişni tasdiqlayman",queue:"Kampaniya yaratiş",history:"Tarix",cancel:"Navbatni bekor qiliş",sent:"Yuborilgan",queued:"Navbatda",uncertain:"Tasdiqlanmagan",claimed:"Jarayonda",cancelled:"Bekor qilingan",note:"Faqat yangilik obunaçilari. Yuboriş uçun alohida xizmat işga tuşiriladi.",error:"Sörov bajarilmadi. Oluvçilar sonini va limitni tekşiring."},
 en:{title:"Broadcasts",all:"All subscribers",audience:"Audience",text:"Message",count:"Recipients",confirm:"I confirm queueing this campaign",queue:"Create campaign",history:"History",cancel:"Cancel queue",sent:"Sent",queued:"Queued",uncertain:"Uncertain",claimed:"Claimed",cancelled:"Cancelled",note:"Separate news subscribers only. Delivery requires an independently enabled worker.",error:"Request failed. Check audience size and limit."}
} as const;
const audiences=["all","uz","ru","en"] as const;
export default function TelegramBroadcastPanel({api,session,lang}:{api:string;session:string;lang:Lang}){
 const t=copy[lang];
 const [audience,setAudience]=useState<Audience>("all"),[draft,setDraft]=useState(""),[confirmed,setConfirmed]=useState(false),[count,setCount]=useState<number|null>(null),[limit,setLimit]=useState(100),[history,setHistory]=useState<Campaign[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(false);
 const retry=useRef<{request_id:string;text:string;audience:Audience;expected_count:number;confirm:true}|null>(null);
 const mutation=useRef<AbortController|null>(null);
 async function request(path:string,signal:AbortSignal,method="GET",body?:unknown){
  const res=await fetch(api.replace(/\/$/,"")+"/api/admin/telegram/broadcasts"+path,{method,signal,cache:"no-store",redirect:"error",credentials:"omit",headers:{Authorization:"Bearer "+session,...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});
  if(!res.ok)throw Error(String(res.status));return res.json();
 }
 useEffect(()=>{
  let disposed=false;let active:AbortController|null=null;
  setCount(null);setConfirmed(false);
  async function refresh(){
   if(disposed||active||document.visibilityState!=="visible")return;
   const c=new AbortController();active=c;const timeout=setTimeout(()=>c.abort(),10000);
   try{
    const [a,h]=await Promise.all([request("/audience?audience="+audience,c.signal),request("",c.signal)]);
    if(!Number.isSafeInteger(a?.count)||a.count<0||a.limit!==100||!Array.isArray(h))throw Error("Invalid");
    if(!disposed&&!c.signal.aborted){setCount(a.count);setLimit(a.limit);setHistory(h);setError(false);}
   }catch{if(!disposed)setError(true);}
   finally{clearTimeout(timeout);if(active===c)active=null;}
  }
  void refresh();const timer=setInterval(()=>void refresh(),60000);
  return()=>{disposed=true;active?.abort();clearInterval(timer);};
 },[api,session,audience]);
 useEffect(()=>()=>{mutation.current?.abort();mutation.current=null;},[]);
 async function run(path:string,body?:unknown){
  if(mutation.current)return;
  const c=new AbortController();mutation.current=c;const timer=setTimeout(()=>c.abort(),12000);setBusy(true);setError(false);
  try{
   await request(path,c.signal,"POST",body);
   if(c.signal.aborted)return;
   if(path===""){retry.current=null;setDraft("");setConfirmed(false);}
   const h=await request("",c.signal);if(Array.isArray(h)&&!c.signal.aborted)setHistory(h);
  }catch(e){if(mutation.current===c){setError(true);if(e instanceof Error&&["409","422","429","403"].includes(e.message)){retry.current=null;setConfirmed(false);}}}
  finally{clearTimeout(timer);if(mutation.current===c){mutation.current=null;setBusy(false);}}
 }
 function create(){
  if(!confirmed||count===null||count<1||count>limit||!draft.trim())return;
  const payload=retry.current??{request_id:crypto.randomUUID(),text:draft.trim(),audience,expected_count:count,confirm:true as const};retry.current=payload;
  void run("",payload);
 }
 return <section><h3>{t.title}</h3><p>{t.note}</p>
  <label style={{display:"grid",gap:6}}>{t.audience}<select value={audience} disabled={busy||!!retry.current} onChange={e=>{setAudience(e.target.value as Audience);setConfirmed(false);}}>{audiences.map(a=><option value={a} key={a}>{a==="all"?t.all:a.toUpperCase()}</option>)}</select></label>
  <p>{t.count}: {count??"—"} / {limit}</p>
  <label style={{display:"grid",gap:6}}>{t.text}<textarea rows={4} maxLength={1000} value={draft} disabled={busy||!!retry.current} onChange={e=>{setDraft(e.target.value);setConfirmed(false);}} style={{width:"100%",fontSize:16,boxSizing:"border-box"}}/></label>
  {draft&&<p style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{draft}</p>}
  <label><input type="checkbox" checked={confirmed} disabled={busy} onChange={e=>setConfirmed(e.target.checked)}/>{t.confirm}</label>
  <button className="secondary-button" type="button" disabled={busy||!confirmed||!draft.trim()||count===null||count<1||count>limit} onClick={create}>{t.queue}</button>
  {error&&<p role="alert">{t.error}</p>}
  <h3>{t.history}</h3>{history.map(h=><article key={h.id} className="admin-overview-scope"><strong>{h.audience==="all"?t.all:h.audience.toUpperCase()} · {new Date(h.created_at*1000).toLocaleString(lang)}</strong><p>{t.sent}: {h.sent}/{h.total} · {t.queued}: {h.queued} · {t.claimed}: {h.claimed} · {t.uncertain}: {h.uncertain}</p>{h.cancelled?<small>{t.cancelled}</small>:h.queued>0&&<button type="button" className="secondary-button" disabled={busy} onClick={()=>void run("/"+h.id+"/cancel")}>{t.cancel}</button>}</article>)}
 </section>;
}
