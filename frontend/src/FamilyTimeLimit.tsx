import {useEffect,useRef,useState} from "react";
import type {Lang} from "./i18n";
import {Clock,ChevronDown} from "lucide-react";
import "./parent-dashboard.css";
import {remainingLeaseMs,nextLeaseRetryMs,leaseStillValid} from "./family_time_clock";
type Allowance={daily_minutes:number;used_seconds:number;remaining_seconds:number|null;lease_seconds:number;day_resets_in:number};
const LIMITS=[0,15,30,45,60,90,120];
function parse(value:unknown):Allowance{
 if(!value||typeof value!=="object")throw Error("Invalid allowance");
 const v=value as Record<string,unknown>;
 const integer=(n:unknown,min:number,max:number):n is number=>typeof n==="number"&&Number.isSafeInteger(n)&&n>=min&&n<=max;
 if(typeof v.daily_minutes!=="number"||!LIMITS.includes(v.daily_minutes)||!integer(v.used_seconds,0,7200)||!integer(v.lease_seconds,0,30)||!integer(v.day_resets_in,1,86400))throw Error("Invalid allowance");
 if(v.daily_minutes===0?v.remaining_seconds!==null||v.lease_seconds!==0:!integer(v.remaining_seconds,0,7200)||v.remaining_seconds!==Math.max(0,v.daily_minutes*60-v.used_seconds))throw Error("Invalid remaining");
 return {daily_minutes:v.daily_minutes,used_seconds:v.used_seconds,remaining_seconds:v.remaining_seconds as number|null,lease_seconds:v.lease_seconds,day_resets_in:v.day_resets_in};
}
async function request(api:string,session:string,path:string,signal:AbortSignal,minutes?:number){
 const r=await fetch(api.replace(/\/$/,"")+"/api/parent-pin/time/"+path,{method:minutes!==undefined?"PUT":path==="lease"?"POST":"GET",headers:{Authorization:"Bearer "+session,"Content-Type":"application/json"},cache:"no-store",redirect:"error",credentials:"omit",signal:AbortSignal.any([signal,AbortSignal.timeout(10000)]),...(minutes!==undefined?{body:JSON.stringify({daily_minutes:minutes})}:{})});
 if(!r.ok)throw Error("Unavailable");
 return parse(await r.json());
}
export function useFamilyTimeGate(api:string,session:string|null,enabled:boolean,childScreen:boolean){
 const [allowed,setAllowed]=useState(false);
 const [reason,setReason]=useState<"checking"|"limit"|"unavailable">("checking");
 const [verified,setVerified]=useState<{session:string;api:string;monotonicDeadline:number;wallDeadline:number}|null>(null);
 useEffect(()=>{
  if(!enabled||!session||!childScreen){setAllowed(false);setVerified(null);return;}
  let stopped=false,timer:number|undefined,expiry:number|undefined,controller:AbortController|null=null;
  let grant:{monotonicDeadline:number;wallDeadline:number}|null=null;
  function stop(){controller?.abort();controller=null;window.clearTimeout(timer);window.clearTimeout(expiry);grant=null;}
  async function tick(){
   stop();setAllowed(false);setReason("checking");
   if(stopped||document.hidden)return;
   const c=new AbortController();controller=c;
   const start=performance.now(),wallStart=Date.now();
   try{
    const s=await request(api,session!,"lease",c.signal);
    if(stopped||c.signal.aborted||document.hidden)return;
    const elapsed=Math.max(performance.now()-start,Date.now()-wallStart);
    const ms=remainingLeaseMs(s.daily_minutes===0?30:s.lease_seconds,elapsed);
    if(ms>0){
     grant={monotonicDeadline:performance.now()+ms,wallDeadline:Date.now()+ms};
     setVerified({session:session!,api,...grant});
     setAllowed(true);
     expiry=window.setTimeout(()=>{setAllowed(false);void tick();},ms);
    }else{
     setReason(s.remaining_seconds!==null&&s.remaining_seconds>0?"checking":"limit");timer=window.setTimeout(()=>void tick(),nextLeaseRetryMs(s.remaining_seconds,s.day_resets_in));
    }
   }catch{if(!stopped&&!c.signal.aborted){setAllowed(false);setReason("unavailable");timer=window.setTimeout(()=>void tick(),30000);}}
  }
  function visibility(){stop();setAllowed(false);if(!document.hidden)void tick();}
  function recheck(){
   if(stopped||document.hidden)return;
   if(grant&&!leaseStillValid(grant.monotonicDeadline,grant.wallDeadline,performance.now(),Date.now()))void tick();
  }
  function pageHide(){stop();setAllowed(false);setVerified(null);}
  function pageShow(){if(!document.hidden&&!grant&&!controller)void tick();else recheck();}
  const watchdog=window.setInterval(recheck,1000);
  setAllowed(false);setVerified(null);void tick();
  document.addEventListener("visibilitychange",visibility);
  window.addEventListener("focus",recheck);
  window.addEventListener("pagehide",pageHide);
  window.addEventListener("pageshow",pageShow);
  return ()=>{stopped=true;stop();window.clearInterval(watchdog);document.removeEventListener("visibilitychange",visibility);window.removeEventListener("focus",recheck);window.removeEventListener("pagehide",pageHide);window.removeEventListener("pageshow",pageShow);};
 },[api,session,enabled,childScreen]);
 return {blocked:enabled&&!!session&&childScreen&&(!allowed||verified?.session!==session||verified?.api!==api||!leaseStillValid(verified.monotonicDeadline,verified.wallDeadline,performance.now(),Date.now())),reason};
}
const copy={
 ru:{title:"Дневной лимит",note:"Тестовый лимит для детских разделов аккаунта. Время выделяется сервером по 30 секунд, даже если ребёнок закрыл страницу раньше. Новый день начинается в 00:00 UTC. Гостевой режим и прямые API-запросы пока не ограничены.",unlock:"Сначала разблокируйте родительский PIN.",none:"Без лимита",minute:"мин.",save:"Сохранить",refresh:"Обновить",used:"Выделено сегодня, мин.",error:"Не удалось подтвердить настройку. Проверьте PIN и обновите данные.",checking:"Проверяем доступное время…",limit:"Время на сегодня закончилось или занято другой сессией.",unavailable:"Не удалось проверить лимит. Проверьте интернет.",parent:"Профиль родителя"},
 uz:{title:"Kunlik limit",note:"Akkauntning bolalar bölimlari uçun sinov limiti. Server 30 soniyadan vaqt ajratadi. Yangi kun UTC 00:00 da başlanadi. Mehmon rejimi va bevosita API hali çeklanmagan.",unlock:"Avval ota-ona PIN kodini oçing.",none:"Limitsiz",minute:"daq.",save:"Saqlash",refresh:"Yangilaş",used:"Bugun ajratilgan daqiqa",error:"Sozlama tasdiqlanmadi. PINni tekşiring va yangilang.",checking:"Vaqt tekşirilmoqda…",limit:"Bugungi vaqt tugadi yoki boshqa seans band.",unavailable:"Limit tekşirilmadi. Internetni tekşiring.",parent:"Ota-ona profili"},
 en:{title:"Daily allowance",note:"Experimental limit for signed-in child screens. The server allocates 30-second blocks even if a page is closed early. The day resets at 00:00 UTC. Guest mode and direct API access are not restricted yet.",unlock:"Unlock your parent PIN first.",none:"Unlimited",minute:"min.",save:"Save",refresh:"Refresh",used:"Allocated today, min.",error:"Could not confirm the setting. Check PIN and refresh.",checking:"Checking available time…",limit:"Today's time is used up or another session has it.",unavailable:"Could not verify the allowance. Check your connection.",parent:"Parent profile"}
} as const;
export function FamilyTimeBlocked({lang,reason,onParent}:{lang:Lang;reason:"checking"|"limit"|"unavailable";onParent:()=>void}){
 const t=copy[lang];
 return <section className="parent-dashboard family-time-blocked"><h2>{t.title}</h2><p role="status">{t[reason]}</p><button type="button" className="parent-account-primary" onClick={onParent}>{t.parent}</button></section>;
}
export function FamilyTimePanel({api,session,lang}:{api:string;session:string;lang:Lang}){
 const t=copy[lang];
 const [status,setStatus]=useState<Allowance|null>(null),[minutes,setMinutes]=useState(0),[error,setError]=useState(false),[busy,setBusy]=useState(false);
 const active=useRef<AbortController|null>(null);
 async function run(save=false){
  if(active.current)return;
  const c=new AbortController();active.current=c;setBusy(true);setError(false);
  try{
   const next=await request(api,session,save?"policy":"status",c.signal,save?minutes:undefined);
   if(active.current===c){setStatus(next);setMinutes(next.daily_minutes);}
  }catch{if(active.current===c){setStatus(null);setError(true);}}
  finally{if(active.current===c){active.current=null;setBusy(false);}}
 }
 useEffect(()=>{void run();return ()=>{active.current?.abort();active.current=null;};},[api,session]);
 return <details className="parent-dashboard"><summary><span className="parent-dashboard-icon"><Clock size={19} aria-hidden="true"/></span><span className="parent-dashboard-title"><strong>{t.title}</strong></span><ChevronDown size={18} aria-hidden="true" className="parent-dashboard-chevron"/></summary><div className="parent-dashboard-content child-reading-panel"><p>{t.note}</p><p>{t.unlock}</p>
 {status&&<><p>{t.used}: {(status.used_seconds/60).toFixed(1)}</p><label>{t.title}<select disabled={busy} value={minutes} onChange={e=>setMinutes(Number(e.target.value))}>{LIMITS.map(n=><option key={n} value={n}>{n?n+" "+t.minute:t.none}</option>)}</select></label><button type="button" className="parent-account-primary" disabled={busy} onClick={()=>void run(true)}>{t.save}</button></>}
 <button type="button" className="parent-account-secondary" disabled={busy} onClick={()=>void run()}>{t.refresh}</button>{error&&<p role="alert">{t.error}</p>}
 </div></details>;
}
