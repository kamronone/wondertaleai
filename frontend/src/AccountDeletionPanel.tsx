import {useRef,useState,type FormEvent} from "react";
import type {Lang} from "./i18n";
import "./account-deletion.css";
const copy={
 ru:{title:"Удалить аккаунт",warning:"Серверный аккаунт и семейные книги будут удалены. Локальные демосказки и публичные загрузки сохранятся. Операция необратима.",password:"Текущий пароль",confirm:"Подтверждаю удаление аккаунта",action:"Удалить навсегда",busy:"Удаление…",failure:"Удаление не подтверждено. Проверьте пароль и соединение. Если связь прервалась, проверьте состояние аккаунта перед повтором."},
 uz:{title:"Akkauntni öçiriş",warning:"Serverdagi akkaunt va oilaviy kitoblar öçiriladi. Mahalliy demo ertaklar va ommaviy yuklamalar saqlanadi. Amalni qaytarib bölmaydi.",password:"Joriy parol",confirm:"Akkauntni öçirişni tasdiqlayman",action:"Butunlay öçiriş",busy:"Öçirilmoqda…",failure:"Öçiriş tasdiqlanmadi. Parol va ulanişni tekşiring. Aloqa uzilgan bölsa, qayta urinişdan oldin akkaunt holatini tekşiring."},
 en:{title:"Delete account",warning:"The server account and family books will be deleted. Local demo stories and public downloads remain. This cannot be undone.",password:"Current password",confirm:"I confirm account deletion",action:"Delete permanently",busy:"Deleting…",failure:"Deletion is not confirmed. Check your password and connection. If the connection was interrupted, check account status before trying again."}
} as const;
export default function AccountDeletionPanel({lang,available,onDelete}:{lang:Lang;available:boolean;onDelete:(password:string)=>Promise<void>}){
 const t=copy[lang];
 const [open,setOpen]=useState(false),[password,setPassword]=useState(""),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(false);
 const inFlight=useRef(false);
 const submit=async(e:FormEvent)=>{
  e.preventDefault();
  if(!available||!confirmed||password.length<12||inFlight.current)return;
  inFlight.current=true;setBusy(true);setError(false);
  const current=password;setPassword("");setConfirmed(false);
  try{await onDelete(current);}catch{setError(true);}finally{inFlight.current=false;setBusy(false);}
 };
 return <details className="account-deletion" open={open} onToggle={e=>{setOpen(e.currentTarget.open);if(!e.currentTarget.open){setPassword("");setConfirmed(false);}}}>
  <summary>{t.title}</summary>
  {open&&<form onSubmit={submit}>
   <p>{t.warning}</p>
   <label>{t.password}<input type="password" autoComplete="current-password" minLength={12} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)} disabled={busy||!available}/></label>
   <label className="account-deletion-confirm"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)} disabled={busy||!available}/>{t.confirm}</label>
   {error&&<p role="alert">{t.failure}</p>}
   <button type="submit" disabled={!available||!confirmed||password.length<12||busy}>{busy?t.busy:t.action}</button>
  </form>}
 </details>;
}
