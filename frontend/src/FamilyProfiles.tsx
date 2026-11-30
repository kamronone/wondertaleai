import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import type { Lang } from "./i18n";
import {Users,ChevronDown} from "lucide-react";
import "./parent-dashboard.css";

import {parseFamilyProfiles,type Child} from "./family_profiles_contract";
type Props={api:string;session:string;lang:Lang};
const copy={
 ru:{title:"Детские профили",info:"До 5 профилей в семейном аккаунте. Доступны только родителю.",name:"Имя или псевдоним",age:"Возраст",add:"Добавить",remove:"Удалить",confirm:"Удалить этот профиль?",empty:"Пока нет детских профилей.",error:"Не удалось обновить профили. Проверьте подключение.",limit:"Можно создать не более пяти профилей.",loading:"Загрузка…",retry:"Повторить",saving:"Сохраняем…"},
 uz:{title:"Bolalar profillari",info:"Oilaviy akkauntda 5 tagacha profil. Faqat ota-onaga oçiq.",name:"Ism yoki taxallus",age:"Yoş",add:"Qöşiş",remove:"Öçiriş",confirm:"Bu profil öçirilsinmi?",empty:"Hali bolalar profili yöq.",error:"Profillarni yangilab bölmadi. Ulanişni tekşiring.",limit:"Besta profil yaratiş mumkin.",loading:"Yuklanmoqda…",retry:"Qayta uriniş",saving:"Saqlanmoqda…"},
 en:{title:"Child profiles",info:"Up to 5 profiles per family account. Parent access only.",name:"Name or nickname",age:"Age",add:"Add child",remove:"Remove",confirm:"Remove this profile?",empty:"No child profiles yet.",error:"Could not update profiles. Check your connection.",limit:"Up to five profiles are allowed.",loading:"Loading…",retry:"Retry",saving:"Saving…"}
} as const;

export function FamilyProfiles({api,session,lang}:Props){
 const t=copy[lang];
 const [children,setChildren]=useState<Child[]>([]);
 const [nickname,setNickname]=useState("");
 const [age,setAge]=useState(6);
 const [busy,setBusy]=useState(false);
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState(false);
 const [attempt,setAttempt]=useState(0);
 const requestEpoch=useRef(0);
 const mutation=useRef<AbortController|null>(null);
 const refresh=useCallback(async(signal?:AbortSignal)=>{
  const response=await fetch(api+"/api/children",{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",credentials:"omit",signal:signal??AbortSignal.timeout(15000)});
  if(!response.ok)throw Error("Child profiles unavailable");
  const rows:unknown=await response.json();
  return parseFamilyProfiles(rows);
 },[api,session]);
 useEffect(()=>{
  const controller=new AbortController();
  const epoch=++requestEpoch.current;
  const timeout=window.setTimeout(()=>controller.abort(),15000);
  setLoading(true);setError(false);setChildren([]);setBusy(false);setNickname("");setAge(6);
  void refresh(controller.signal).then(rows=>{if(requestEpoch.current===epoch)setChildren(rows);}).catch(()=>{if(requestEpoch.current===epoch)setError(true);}).finally(()=>{window.clearTimeout(timeout);if(requestEpoch.current===epoch)setLoading(false);});
  return ()=>{++requestEpoch.current;window.clearTimeout(timeout);controller.abort();mutation.current?.abort();mutation.current=null;};
 },[refresh,attempt]);
 const add=async(event:FormEvent)=>{
  event.preventDefault();
  if(mutation.current||busy||loading||error||children.length>=5||!nickname.trim()||nickname.trim().length>45||!Number.isInteger(age)||age<2||age>14)return;
  const controller=new AbortController();mutation.current=controller;
  const timeout=window.setTimeout(()=>controller.abort(),15000);
  setBusy(true);
  const epoch=requestEpoch.current;
  try{
   const response=await fetch(api+"/api/children",{method:"POST",headers:{Authorization:"Bearer "+session,"Content-Type":"application/json"},body:JSON.stringify({nickname:nickname.trim(),age}),cache:"no-store",redirect:"error",credentials:"omit",signal:controller.signal});
   if(!response.ok)throw Error("Create failed");
   const rows=await refresh(controller.signal);
   if(requestEpoch.current===epoch){setChildren(rows);setNickname("");setError(false);}
  }catch{if(requestEpoch.current===epoch)setError(true);}finally{window.clearTimeout(timeout);if(mutation.current===controller)mutation.current=null;if(requestEpoch.current===epoch)setBusy(false);}
 };
 const remove=async(child:Child)=>{
  if(mutation.current||busy||loading||error||!children.some(row=>row.id===child.id)||!window.confirm(t.confirm))return;
  const controller=new AbortController();mutation.current=controller;
  const timeout=window.setTimeout(()=>controller.abort(),15000);
  setBusy(true);
  const epoch=requestEpoch.current;
  try{
   const response=await fetch(api+"/api/children/"+encodeURIComponent(child.id),{method:"DELETE",headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",credentials:"omit",signal:controller.signal});
   if(!response.ok)throw Error("Delete failed");
   const rows=await refresh(controller.signal);
   if(requestEpoch.current===epoch){setChildren(rows);setError(false);}
  }catch{if(requestEpoch.current===epoch)setError(true);}finally{window.clearTimeout(timeout);if(mutation.current===controller)mutation.current=null;if(requestEpoch.current===epoch)setBusy(false);}
 };
 return <details className="parent-dashboard family-profile-disclosure" aria-label={t.title}>
  <summary><span className="parent-dashboard-icon"><Users size={19} aria-hidden="true"/></span><span className="parent-dashboard-title"><strong>{t.title}</strong><small>{!loading&&!error?children.length+"/5":t.title}</small></span><ChevronDown size={18} aria-hidden="true" className="parent-dashboard-chevron"/></summary>
  <div className="parent-dashboard-content child-reading-panel" aria-busy={loading||busy}>
  <p className="parent-dashboard-note">{t.info}</p>
  {loading?<p role="status">{t.loading}</p>:error?<div role="alert"><p className="parent-account-error">{t.error}</p><button type="button" className="parent-account-secondary" onClick={()=>setAttempt(n=>n+1)} disabled={busy}>{t.retry}</button></div>:<>
   {children.length===0?<p className="parent-account-muted">{t.empty}</p>:<ul className="family-profile-list">{children.map(child=><li key={child.id}><span>{child.nickname} · {child.age}</span> <button type="button" className="parent-account-secondary" disabled={busy} onClick={()=>void remove(child)}>{t.remove}</button></li>)}</ul>}
   {children.length<5?<form className="family-profile-form" onSubmit={add}>
    <label>{t.name}<input value={nickname} disabled={busy} onChange={e=>setNickname(e.target.value)} maxLength={45} required autoComplete="off"/></label>
    <label>{t.age}<input type="number" min={2} max={14} value={age} disabled={busy} onChange={e=>setAge(Number(e.target.value))} required/></label>
    <button type="submit" className="parent-account-primary" disabled={busy||!nickname.trim()}>{busy?t.saving:t.add}</button>
   </form>:<p className="parent-account-muted">{t.limit}</p>}
  </>}
 </div></details>;
}
