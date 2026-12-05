import {useEffect,useRef,useState,type FormEvent} from "react";
import type {Lang} from "./i18n";
import {telegramAssertion} from "./telegram_account";
const copy={
 ru:{title:"Новости Telegram",on:"Уведомления включены",off:"Уведомления выключены",hint:"Получайте новости WonderTale. Эта подписка не влияет на уведомления о квестах.",enable:"Включить уведомления",disable:"Выключить уведомления",password:"Текущий пароль",consent:"Я совершеннолетний и согласен получать новости WonderTale",error:"Не удалось изменить настройки. Проверьте привязку Telegram, пароль и соединение."},
 uz:{title:"Telegram yangiliklari",on:"Xabarlar yoqilgan",off:"Xabarlar öçirilgan",hint:"WonderTale yangiliklarini oling. Bu obuna kvest xabarlariga ta’sir qilmaydi.",enable:"Xabarlarni yoqiş",disable:"Xabarlarni öçiriş",password:"Joriy parol",consent:"Voyaga yetganman va WonderTale yangiliklarini olişga roziman",error:"Sozlamani özgartirib bölmadi. Telegram ulanişi, parol va internetni tekşiring."},
 en:{title:"Telegram news",on:"Notifications enabled",off:"Notifications disabled",hint:"Receive WonderTale news. This subscription is separate from quest results.",enable:"Enable notifications",disable:"Disable notifications",password:"Current password",consent:"I am an adult and agree to receive WonderTale news",error:"Unable to update settings. Check your Telegram link, password and connection."}
} as const;
export default function TelegramNewsSettings({api,session,lang}:{api:string;session:string;lang:Lang}){
 const t=copy[lang];
 const [enabled,setEnabled]=useState<boolean|null>(null),[password,setPassword]=useState(""),[consent,setConsent]=useState(false),[error,setError]=useState(false),[busy,setBusy]=useState(false);
 const pending=useRef<AbortController|null>(null);
 useEffect(()=>{
   const c=new AbortController();const timer=setTimeout(()=>c.abort(),8000);
   fetch(api+"/api/telegram-news",{headers:{Authorization:"Bearer "+session},cache:"no-store",signal:c.signal})
    .then(async r=>{if(r.ok){const d=await r.json();if(!c.signal.aborted&&typeof d.enabled==="boolean")setEnabled(d.enabled);}}).catch(()=>{}).finally(()=>clearTimeout(timer));
   return ()=>{clearTimeout(timer);c.abort();pending.current?.abort();pending.current=null;};
 },[api,session]);
 const change=async(e:FormEvent)=>{
   e.preventDefault();if(pending.current||enabled===null)return;
   const assertion=telegramAssertion();
   if(!enabled&&(!assertion||!consent||password.length<12))return;
   const c=new AbortController();pending.current=c;const timer=setTimeout(()=>c.abort(),12000);
   const body=enabled?undefined:JSON.stringify({init_data:assertion,password,language:lang,consent:true});
   setPassword("");setConsent(false);setBusy(true);setError(false);
   try{
     const r=await fetch(api+"/api/telegram-news",{method:enabled?"DELETE":"POST",headers:{Authorization:"Bearer "+session,"Content-Type":"application/json"},body,signal:c.signal,cache:"no-store"});
     if(!r.ok)throw Error("Rejected");
     const d=await r.json();if(typeof d.enabled!=="boolean")throw Error("Invalid response");
     if(!c.signal.aborted)setEnabled(d.enabled);
   }catch{if(pending.current===c)setError(true);}
   finally{clearTimeout(timer);if(pending.current===c){pending.current=null;setBusy(false);}}
 };
 if(enabled===null)return null;
 return <details className="wt-quest-details"><summary>{t.title}</summary><form className="wt-quest-controls" onSubmit={change}>
   <strong>{enabled?t.on:t.off}</strong><p>{t.hint}</p>
   {!enabled&&<><label><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} required/>{t.consent}</label><label>{t.password}<input style={{width:"100%",minWidth:0}} type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} minLength={12} maxLength={128} required/></label></>}
   <button type="submit" className="secondary-button" disabled={busy||(!enabled&&(!telegramAssertion()||!consent||password.length<12))}>{enabled?t.disable:t.enable}</button>
   {error&&<p className="wt-quest-error" role="alert">{t.error}</p>}
 </form></details>;
}
