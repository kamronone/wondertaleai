import {useEffect,useRef,useState} from "react";
import {Gift,Send,ChevronDown,Trash2} from "lucide-react";
import type {Lang} from "./i18n";
import {telegramAssertion} from "./telegram_account";
import {giftKinds,giftCode,safeGiftLink,parseGift,type GiftKind,type Gift as GiftData} from "./wondergift_contract";
import "./wondergift.css";
const copy={
 ru:{title:"Волшебные подарки",subtitle:"Подари другу немного сказки",dragon:"Дракончик",castle:"Волшебный замок",star:"Сказочная звезда",login:"Войти в аккаунт",consent:"Я родитель или законный представитель и хочу отправить готовую открытку.",create:"Создать подарок",send:"Отправить другу",received:"Получен",sent:"Мои подарки",inbox:"Моя коллекция",open:"Открыть подарок",opened:"Подарок в коллекции!",remove:"Удалить приглашение",confirm:"Удалить неоткрытый подарок?",error:"Подарок недоступен или запрос не выполнен.",close:"Закрыть",note:"Бесплатные открытки без личных данных. Ссылка действует семь дней.",loading:"Загрузка…"},
 uz:{title:"Sehrli sovğalar",subtitle:"Döstingizga ertak sovğa qiling",dragon:"Ajdarça",castle:"Sehrli qasr",star:"Ertak yulduzi",login:"Akkauntga kiriş",consent:"Men ota-ona yoki qonuniy vakilman va tayyor otkritka yubormoqçiman.",create:"Sovğa yaratiş",send:"Döstga yuboriş",received:"Qabul qilindi",sent:"Sovğalarim",inbox:"Kolleksiyam",open:"Sovğani oçiş",opened:"Sovğa kolleksiyada!",remove:"Taklifni öçiriş",confirm:"Oçilmagan sovğa öçirilsinmi?",error:"Sovğa mavjud emas yoki sörov bajarilmadi.",close:"Yopiş",note:"Şaxsiy ma’lumotlarsiz bepul otkritkalar. Havola yetti kun amal qiladi.",loading:"Yuklanmoqda…"},
 en:{title:"Magic gifts",subtitle:"Send a little magic to a friend",dragon:"Little dragon",castle:"Magic castle",star:"Fairy tale star",login:"Sign in",consent:"I am a parent or legal guardian and want to share a ready-made greeting card.",create:"Create gift",send:"Send to a friend",received:"Received",sent:"My gifts",inbox:"My collection",open:"Open gift",opened:"Gift in your collection!",remove:"Delete invitation",confirm:"Delete unopened gift?",error:"Gift unavailable or request failed.",close:"Close",note:"Free greeting cards without personal data. Links last seven days.",loading:"Loading…"}
} as const;
function launch(){const raw=telegramAssertion()??new URLSearchParams(location.hash.slice(1)).get("tgWebAppData");return raw?giftCode(raw):null;}
function Art({kind}:{kind:GiftKind}){return kind==="star"?<span className="wt-gift-star" aria-hidden="true">⭐</span>:<img src={kind==="dragon"?"/images/create-dragon.png":"/images/library-magic-castle.png"} alt="" loading="lazy"/>;}
export default function WonderGift({api,session,lang,onAccount,embedded=false}:{api:string;session:string|null;lang:Lang;onAccount:()=>void;embedded?:boolean}){
 const t=copy[lang];
 const [incoming,setIncoming]=useState(launch),[open,setOpen]=useState(()=>embedded||!!launch()),[available,setAvailable]=useState(!session);
 const [kind,setKind]=useState<GiftKind>("dragon"),[consent,setConsent]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(false);
 const [sent,setSent]=useState<GiftData[]>([]),[inbox,setInbox]=useState<{kind:GiftKind;received_at:number}[]>([]);
 const [preview,setPreview]=useState<{kind:GiftKind;claimed:boolean}|null>(null);
 const active=useRef<AbortController|null>(null),retry=useRef<{kind:GiftKind;request_id:string}|null>(null);
 useEffect(()=>{const ready=()=>{const code=launch();if(code){setIncoming(code);setOpen(true);}};ready();window.addEventListener("wondertale:telegram-ready",ready);return()=>window.removeEventListener("wondertale:telegram-ready",ready);},[]);
 useEffect(()=>()=>{active.current?.abort();active.current=null;},[]);
 async function request(path:string,signal:AbortSignal,method="GET",body?:unknown){
  if(!session)throw Error("Session required");
  const res=await fetch(api+"/api/wondergift"+path,{method,signal,cache:"no-store",headers:{Authorization:"Bearer "+session,...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});
  if(!res.ok)throw Error("Rejected");
  return res.status===204?null:await res.json();
 }
 async function run(task:(signal:AbortSignal)=>Promise<void>){
  if(active.current)return;
  const c=new AbortController();active.current=c;const timer=setTimeout(()=>c.abort(),12000);
  setBusy(true);setError(false);
  try{await task(c.signal);}catch{if(active.current===c)setError(true);}
  finally{clearTimeout(timer);if(active.current===c){active.current=null;setBusy(false);}}
 }
 async function refresh(signal:AbortSignal){
  const [a,b]=await Promise.all([request("/mine",signal),request("/inbox",signal)]);
  if(!Array.isArray(a)||!Array.isArray(b))throw Error("Invalid data");
  if(signal.aborted)return;
  setSent(a.map(parseGift).filter((v):v is GiftData=>v!==null));
  setInbox(b.filter(v=>v&&giftKinds.includes(v.kind)&&Number.isSafeInteger(v.received_at)));
  setAvailable(true);
 }
 async function getIncoming(code:string,signal:AbortSignal){
  const d=await request("/"+code,signal);
  if(!d||!giftKinds.includes(d.kind)||typeof d.claimed!=="boolean")throw Error("Invalid gift");
  if(!signal.aborted)setPreview(d);
 }
 useEffect(()=>{
  if(!session)return;
  void run(async signal=>{await refresh(signal);if(incoming)await getIncoming(incoming,signal);});
 },[api,session,incoming]);
 useEffect(()=>{
  if(!open||!session||!available)return;
  const refreshOnFocus=()=>void run(refresh);
  window.addEventListener("focus",refreshOnFocus);
  return()=>window.removeEventListener("focus",refreshOnFocus);
 },[open,session,available]);
 const create=()=>void run(async signal=>{
  const payload=retry.current??{kind,request_id:crypto.randomUUID()};retry.current=payload;
  const g=parseGift(await request("",signal,"POST",{...payload,confirm_share:true}));
  if(!g)throw Error("Invalid gift");
  if(!signal.aborted){retry.current=null;setConsent(false);setSent(old=>[g,...old.filter(v=>v.code!==g.code)].slice(0,50));}
 });
 const share=(g:GiftData)=>{
  const link=safeGiftLink(g.share_url,g.code);if(!link)return;
  const url="https://t.me/share/url?url="+encodeURIComponent(link)+"&text="+encodeURIComponent(t.subtitle+" 🎁");
  const app=(window as Window&{Telegram?:{WebApp?:{openTelegramLink?:(url:string)=>void}}}).Telegram?.WebApp;
  if(app?.openTelegramLink&&telegramAssertion())app.openTelegramLink(url);else window.open(url,"_blank","noopener,noreferrer");
 };
 const claim=()=>void run(async signal=>{
  if(!incoming)return;
  const d=await request("/"+incoming+"/claim",signal,"POST",{confirm_receive:true});
  if(!d||!giftKinds.includes(d.kind)||d.claimed!==true)throw Error("Invalid claim");
  if(!signal.aborted){setPreview(d);window.dispatchEvent(new Event("wondertale:collection-refresh"));}
  await refresh(signal);
 });
 const remove=(g:GiftData)=>{if(!window.confirm(t.confirm))return;void run(async signal=>{await request("/"+g.code,signal,"DELETE");if(!signal.aborted)setSent(old=>old.filter(v=>v.code!==g.code));});};
 if(!available&&!incoming)return embedded?<p role="status">{error?t.error:t.loading}</p>:null;
 return <section className="wt-gifts" aria-label={t.title}>
  <button className="wt-gift-heading" type="button" aria-expanded={open} disabled={embedded} onClick={()=>{setOpen(v=>!v);if(!open&&session)void run(refresh);}}><span className="wt-gift-icon"><Gift size={21}/></span><span><strong>{t.title}</strong><small>{t.subtitle}</small></span><ChevronDown size={17}/></button>
  {open&&<div className="wt-gift-body">
   {!session?<button type="button" className="secondary-button" onClick={onAccount}>{t.login}</button>:<>
    {incoming&&<div className="wt-gift-reveal">
     {preview?<><div className={preview.claimed?"wt-gift-art revealed":"wt-gift-art"}>{preview.claimed?<Art kind={preview.kind}/>:<span aria-hidden="true">🎁</span>}</div>
     <strong role="status">{preview.claimed?t.opened:t[preview.kind]}</strong>
     {!preview.claimed&&<button type="button" className="primary-button" disabled={busy} onClick={claim}>{t.open}</button>}</>:null}
     <button type="button" className="text-link" disabled={busy} onClick={()=>{setIncoming(null);setPreview(null);}}>{t.close}</button>
    </div>}
    {!incoming&&available&&<>
     <div className="wt-gift-choices">{giftKinds.map(k=><button type="button" key={k} aria-pressed={kind===k} disabled={busy||!!retry.current} onClick={()=>setKind(k)}><div className="wt-gift-art"><Art kind={k}/></div><strong>{t[k]}</strong></button>)}</div>
     <p>{t.note}</p><label className="wt-gift-consent"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} disabled={busy}/>{t.consent}</label>
     <button type="button" className="primary-button" disabled={busy||!consent} onClick={create}>{t.create}</button>
     {sent.length>0&&<><strong>{t.sent}</strong>{sent.map(g=><article className="wt-gift-row" key={g.code}><strong>{t[g.kind]}</strong>{g.received?<small>{t.received}</small>:<div className="wt-gift-actions"><button className="secondary-button" type="button" disabled={busy} onClick={()=>share(g)}><Send size={15}/>{t.send}</button><button className="secondary-button" type="button" disabled={busy} aria-label={t.remove} onClick={()=>remove(g)}><Trash2 size={16}/></button></div>}</article>)}</>}
     {inbox.length>0&&<><strong>{t.inbox}</strong><div className="wt-gift-collection">{inbox.map((g,i)=><div key={g.received_at+":"+i}><div className="wt-gift-art"><Art kind={g.kind}/></div><small>{t[g.kind]}</small></div>)}</div></>}
    </>}
   </>}
   {busy&&<p role="status">{t.loading}</p>}{error&&<p role="alert">{t.error}</p>}
  </div>}
 </section>;
}
