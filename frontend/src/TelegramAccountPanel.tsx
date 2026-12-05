import {useEffect,useRef,useState,type FormEvent} from "react";
import {Send, Link2, Unlink2} from "lucide-react";
import type {Lang} from "./i18n";
import {telegramAssertion, readTelegramLinkState, telegramAuthPayload, type TelegramLinkState} from "./telegram_account";
import "./telegram-account.css";

const copy = {
 ru:{title:"Telegram",login:"Войти через Telegram",link:"Привязать Telegram",unlink:"Отвязать Telegram",linked:"Telegram подключён",inactive:"Подтвердите привязку заново",hint:"Для первой привязки войдите в родительский аккаунт по email и паролю.",adult:"Я родитель или законный представитель и использую свой аккаунт Telegram.",password:"Текущий пароль",warning:"После отвязки потребуется заново войти во всех устройствах.",expired:"Откройте Mini App заново, чтобы получить свежие данные входа.",failed:"Не удалось выполнить запрос. Проверьте пароль или откройте Mini App заново.",unavailable:"Подключение Telegram пока недоступно.",busy:"Подключение…",done:"Telegram подключён. При следующем открытии можно войти через Telegram."},
 uz:{title:"Telegram",login:"Telegram orqali kiriş",link:"Telegramni bağlaş",unlink:"Telegramni uzib qöyiş",linked:"Telegram ulandi",inactive:"Qayta tasdiqlang",hint:"Avval email va parol orqali ota-ona akkauntiga kiring.",adult:"Men ota-ona yoki qonuniy vakilman va öz Telegram akkauntimdan foydalanaman.",password:"Joriy parol",warning:"Uzilgandan söng barça qurilmalarda qayta kiriş kerak.",expired:"Yangi kiriş ma’lumotlari uçun Mini App’ni qayta oçing.",failed:"Sörov bajarilmadi. Parolni tekşiring yoki Mini App’ni qayta oçing.",unavailable:"Telegram ulanişi hozirça mavjud emas.",busy:"Ulanmoqda…",done:"Telegram ulandi. Keyingi safar Telegram orqali kiriş mumkin."},
 en:{title:"Telegram",login:"Sign in with Telegram",link:"Link Telegram",unlink:"Unlink Telegram",linked:"Telegram linked",inactive:"Confirm the link again",hint:"First, sign in to your parent account using your email and password.",adult:"I am a parent or legal guardian and use my own Telegram account.",password:"Current password",warning:"Unlinking signs you out on all devices.",expired:"Reopen the Mini App to obtain fresh sign-in data.",failed:"Unable to complete the request. Check your password or reopen the Mini App.",unavailable:"Telegram connection is not available yet.",busy:"Connecting…",done:"Telegram linked. Next time, you can sign in with Telegram."}
} as const;

type Props = {lang:Lang;api:string;session:string|null;onLogin:(token:string)=>Promise<boolean>;onLogout:()=>void};

export function TelegramAccountPanel({lang,api,session,onLogin,onLogout}:Props) {
 const t=copy[lang];
 const [inTelegram,setInTelegram]=useState(()=>Boolean(telegramAssertion()));
 const [enabled,setEnabled]=useState(false);
 const [state,setState]=useState<TelegramLinkState|null>(null);
 const [password,setPassword]=useState("");
 const [adult,setAdult]=useState(false);
 const [unlink,setUnlink]=useState(false);
 const [busy,setBusy]=useState(false);
 const [message,setMessage]=useState<"expired"|"failed"|"done"|null>(null);
 const pending=useRef<AbortController|null>(null);
 useEffect(()=>{
   const ready=()=>setInTelegram(Boolean(telegramAssertion()));
   ready();window.addEventListener("wondertale:telegram-ready",ready);
   return ()=>window.removeEventListener("wondertale:telegram-ready",ready);
 },[]);
 useEffect(()=>{
   if(!api||(!session&&!inTelegram))return;
   const abort=new AbortController();
   setEnabled(false);setState(null);
   const path=session?"/status":"/config";
   const headers:Record<string,string>=session?{Authorization:"Bearer "+session}:{};
   const timeout=setTimeout(()=>abort.abort(),8000);
   fetch(api+"/api/auth/telegram"+path,{headers,cache:"no-store",signal:abort.signal})
     .then(async res=>{
       if(!res.ok)return;
       const data=await res.json();
       if(abort.signal.aborted)return;
       if(session){const link=readTelegramLinkState(data);if(link){setState(link);setEnabled(true);}}
       else if(data?.enabled===true)setEnabled(true);
     }).catch(()=>{}).finally(()=>clearTimeout(timeout));
   return ()=>{clearTimeout(timeout);abort.abort();};
 },[api,session,inTelegram]);
 useEffect(()=>()=>{pending.current?.abort();pending.current=null;},[]);
 if(!session&&!inTelegram)return null;
 if(!enabled||session&&!state)return null;
 if(session&&!inTelegram&&!state?.linked)return null;
 const action: "login"|"link"|"unlink"=session?(unlink?"unlink":"link"):"login";
 const canLink=Boolean(inTelegram&&(!state?.active));
 const needsPassword=action!=="login";
 const allowed=action==="unlink"?Boolean(state?.linked&&password.length>=12):
   adult&&inTelegram&&(!needsPassword||password.length>=12);
 const submit=async(e:FormEvent)=>{
   e.preventDefault();
   if(!allowed||pending.current)return;
   const assertion=action==="unlink"?null:telegramAssertion();
   if(action!=="unlink"&&!assertion){setMessage("expired");return;}
   const abort=new AbortController();pending.current=abort;
   const timer=setTimeout(()=>abort.abort(),12000);
   setBusy(true);setMessage(null);
   const confirmed=password;setPassword("");setAdult(false);
   try{
     const headers:Record<string,string>={"Content-Type":"application/json"};
     if(session)headers.Authorization="Bearer "+session;
     const res=await fetch(api+"/api/auth/telegram/"+action,{
       method:"POST",headers,cache:"no-store",signal:abort.signal,
       body:JSON.stringify(telegramAuthPayload(action,assertion,confirmed))
     });
     if(!res.ok){if(res.status===401){setMessage("expired");return;}throw Error("Request rejected");}
     const data=await res.json();
     if(abort.signal.aborted)return;
     if(action==="login"){
       if(typeof data?.access_token!=="string"||!await onLogin(data.access_token))throw Error("Invalid session");
     }else if(action==="link"){
       const next=readTelegramLinkState(data);
       if(!next?.active)throw Error("Link not confirmed");
       setState(next);setMessage("done");
     }else{
       if(data?.linked!==false||data?.reauthentication_required!==true)throw Error("Unlink not confirmed");
       onLogout();
     }
   }catch{if(pending.current===abort)setMessage("failed");}
   finally{clearTimeout(timer);if(pending.current===abort){pending.current=null;setBusy(false);}}
 };
 return <section className="parent-account-card wt-telegram-account" aria-label={t.title}>
   <div className="wt-telegram-heading"><span className="wt-telegram-icon"><Send size={19} aria-hidden="true"/></span><strong>{t.title}</strong></div>
   {state?.linked&&<p className="parent-account-muted" role="status">{state.active?t.linked:t.inactive}</p>}
   {!session&&<p className="parent-account-muted">{t.hint}</p>}
   {(!session||canLink||unlink)&&<form onSubmit={submit}>
     {action==="unlink"?<p className="parent-account-muted">{t.warning}</p>:
       <label className="wt-telegram-consent"><input type="checkbox" checked={adult} onChange={e=>setAdult(e.target.checked)} disabled={busy} required/><span>{t.adult}</span></label>}
     {needsPassword&&<label>{t.password}<input type="password" autoComplete="current-password" required minLength={12} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} disabled={busy}/></label>}
     <button className="parent-account-primary" type="submit" disabled={!allowed||busy}>{action==="unlink"?<Unlink2 size={17}/>:<Link2 size={17}/>} {busy?t.busy:t[action]}</button>
   </form>}
   {state?.linked&&<button className="parent-account-secondary" type="button" disabled={busy} onClick={()=>{setUnlink(v=>!v);setPassword("");setAdult(false);setMessage(null);}}>{unlink?"× "+t.unlink:t.unlink}</button>}
   {message&&<p className={message==="done"?"parent-account-notice":"parent-account-error"} role={message==="done"?"status":"alert"}>{t[message]}</p>}
 </section>;
}
