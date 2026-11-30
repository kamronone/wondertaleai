import {useEffect,useRef,useState} from "react";
import {LockKeyhole,ChevronDown} from "lucide-react";
import type {Lang} from "./i18n";
type PinStatus={configured:boolean;unlocked_until:number;retry_after:number};
function parse(value:unknown):PinStatus{
 if(!value||typeof value!=="object")throw Error("Invalid status");
 const v=value as Record<string,unknown>;
 if(typeof v.configured!=="boolean"||typeof v.unlocked_until!=="number"||!Number.isSafeInteger(v.unlocked_until)||v.unlocked_until<0||typeof v.retry_after!=="number"||!Number.isSafeInteger(v.retry_after)||v.retry_after<0||v.retry_after>900||(!v.configured&&v.unlocked_until!==0))throw Error("Invalid status");
 return {configured:v.configured,unlocked_until:v.unlocked_until,retry_after:v.retry_after};
}
const copy={
 ru:{title:"Родительский PIN",note:"Тестовый режим. PIN защищает только функции, подключённые к серверной проверке. Существующие настройки чтения пока не защищены.",password:"Пароль аккаунта",pin:"PIN из 6 цифр",setup:"Создать PIN",reset:"Изменить PIN",unlock:"Разблокировать",lock:"Заблокировать",refresh:"Обновить статус",locked:"Заблокировано",unlocked:"Разблокировано на 5 минут",unconfigured:"PIN не настроен",limited:"Слишком много попыток. Подождите и обновите статус.",error:"Не удалось подтвердить действие. Обновите статус.",loading:"Загрузка…"},
 uz:{title:"Ota-ona PIN kodi",note:"Sinov rejimi. PIN faqat server tekşiruviga ulangan funksiyalarni himoya qiladi. Oqiş sozlamalari hali himoyalanmagan.",password:"Akkaunt paroli",pin:"6 raqamli PIN",setup:"PIN yaratiş",reset:"PINni özgartiriş",unlock:"Oçiş",lock:"Bloklaş",refresh:"Holatni yangilaş",locked:"Bloklangan",unlocked:"5 daqiqaga oçiq",unconfigured:"PIN sozlanmagan",limited:"Urinişlar juda köp. Kuting va holatni yangilang.",error:"Amal tasdiqlanmadi. Holatni yangilang.",loading:"Yuklanmoqda…"},
 en:{title:"Parent PIN",note:"Test mode. Only routes connected to the server PIN check are protected. Existing reading settings are not protected yet.",password:"Account password",pin:"6-digit PIN",setup:"Create PIN",reset:"Change PIN",unlock:"Unlock",lock:"Lock",refresh:"Refresh status",locked:"Locked",unlocked:"Unlocked for up to 5 minutes",unconfigured:"PIN not configured",limited:"Too many attempts. Wait and refresh status.",error:"Could not confirm action. Refresh status.",loading:"Loading…"}
} as const;
export default function ParentPinPanel({api,session,lang}:{api:string;session:string;lang:Lang}){
 const t=copy[lang],base=api.replace(/\/$/,"")+"/api/parent-pin";
 const [status,setStatus]=useState<PinStatus|null>(null),[password,setPassword]=useState(""),[pin,setPin]=useState(""),[editing,setEditing]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(false),[limited,setLimited]=useState(false);
 const active=useRef<AbortController|null>(null);
 const valid=/^[0-9]{6}$/.test(pin);
 async function run(action:"status"|"setup"|"unlock"|"lock"="status"){
  if(active.current)return;
  const c=new AbortController();active.current=c;setBusy(true);setError(false);setLimited(false);
  const options={headers:{Authorization:"Bearer "+session,"Content-Type":"application/json"},cache:"no-store" as const,redirect:"error" as const,credentials:"omit" as const,signal:AbortSignal.any([c.signal,AbortSignal.timeout(15000)])};
  try{
   if(action!=="status"){
    const response=await fetch(base+"/"+action,{...options,method:action==="setup"?"PUT":"POST",...(action==="lock"?{}:{body:JSON.stringify(action==="setup"?{password,pin}:{pin})})});
    if(response.status===429){if(active.current===c){setLimited(true);setStatus(null);}return;}
    if(!response.ok)throw Error("Unconfirmed");
    if(active.current===c)setEditing(false);
   }
   const response=await fetch(base+"/status",options);
   if(!response.ok)throw Error("Unavailable");
   const next=parse(await response.json());
   if(active.current===c){setStatus(next);setLimited(next.retry_after>0);}
  }catch{if(active.current===c){setStatus(null);setError(true);}}
  finally{if(active.current===c){active.current=null;setBusy(false);setPassword("");setPin("");}}
 }
 useEffect(()=>{setStatus(null);setPassword("");setPin("");setEditing(false);void run();return()=>{active.current?.abort();active.current=null;};},[api,session]);
 useEffect(()=>{
  if(!status?.unlocked_until)return;
  const timer=window.setTimeout(()=>setStatus(previous=>previous?{...previous,unlocked_until:0}:null),Math.max(0,status.unlocked_until*1000-Date.now()));
  return ()=>window.clearTimeout(timer);
 },[status?.unlocked_until]);
 const unlocked=!!status&&status.unlocked_until>Date.now()/1000;
 const configuring=!!status&&(!status.configured||editing);
 return <details className="parent-dashboard" onToggle={e=>{if(!e.currentTarget.open){setPassword("");setPin("");setEditing(false);}}}>
 <summary><span className="parent-dashboard-icon"><LockKeyhole size={19} aria-hidden="true"/></span><span className="parent-dashboard-title"><strong>{t.title}</strong></span><ChevronDown size={18} aria-hidden="true" className="parent-dashboard-chevron"/></summary>
 <div className="parent-dashboard-content child-reading-panel" aria-busy={busy}>
 <p className="parent-dashboard-note">{t.note}</p>
 {status&&<p role="status">{!status.configured?t.unconfigured:unlocked?t.unlocked:t.locked}</p>}
 {busy&&<p role="status">{t.loading}</p>}{error&&<p role="alert">{t.error}</p>}{limited&&<p role="alert">{t.limited}</p>}
 <button type="button" className="parent-account-secondary" disabled={busy} onClick={()=>void run()}>{t.refresh}</button>
 {status&&!limited&&<>
 {configuring&&<label>{t.password}<input type="password" autoComplete="current-password" value={password} maxLength={128} onChange={e=>setPassword(e.target.value)}/></label>}
 {(configuring||!unlocked)&&<label>{t.pin}<input type="password" inputMode="numeric" autoComplete="off" value={pin} maxLength={6} onChange={e=>setPin(e.target.value.replace(/[^0-9]/g,"").slice(0,6))}/></label>}
 {configuring?<button type="button" className="parent-account-primary" disabled={busy||!valid||!password} onClick={()=>void run("setup")}>{status.configured?t.reset:t.setup}</button>:unlocked?<button type="button" className="parent-account-secondary" disabled={busy} onClick={()=>void run("lock")}>{t.lock}</button>:<button type="button" className="parent-account-primary" disabled={busy||!valid} onClick={()=>void run("unlock")}>{t.unlock}</button>}
 {status.configured&&!editing&&<button type="button" className="parent-account-secondary" disabled={busy} onClick={()=>{setPin("");setEditing(true);}}>{t.reset}</button>}
 </>}
 </div></details>;
}
