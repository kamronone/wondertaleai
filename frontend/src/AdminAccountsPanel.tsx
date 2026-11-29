import {useEffect,useRef,useState} from "react";
import {parseAccountPage,parseRevocation,type AccountPage} from "./admin_accounts";
const copy={
 ru:{title:"Управление аккаунтами",loading:"Загрузка…",error:"Не удалось загрузить аккаунты.",denied:"Доступ запрещён или сессия истекла.",empty:"Аккаунтов нет.",prev:"Назад",next:"Далее",refresh:"Обновить",verified:"Подтверждён",unverified:"Не подтверждён",protected:"Администратор",revoke:"Завершить сессии",confirm:"Завершить все действующие сессии этого аккаунта? Повторный вход останется доступным.",cancel:"Отмена",apply:"Подтвердить",success:"Завершено сессий:",unknown:"Не удалось подтвердить результат. Не повторяйте операцию автоматически.",note:"Только Preview. Это выход из аккаунта, а не блокировка."},
 uz:{title:"Akkauntlarni boşqariş",loading:"Yuklanmoqda…",error:"Akkauntlarni yuklab bölmadi.",denied:"Ruxsat yöq yoki sessiya tugagan.",empty:"Akkauntlar yöq.",prev:"Orqaga",next:"Keyingi",refresh:"Yangilaş",verified:"Tasdiqlangan",unverified:"Tasdiqlanmagan",protected:"Administrator",revoke:"Sessiyalarni tugatiş",confirm:"Akkauntning barcha faol sessiyalari tugatilsinmi? Qayta kiriş mumkin.",cancel:"Bekor qiliş",apply:"Tasdiqlaş",success:"Tugatilgan sessiyalar:",unknown:"Natijani tasdiqlab bölmadi. Amalni avtomatik takrorlamang.",note:"Faqat Preview. Akkaunt bloklanmaydi."},
 en:{title:"Account management",loading:"Loading…",error:"Unable to load accounts.",denied:"Access denied or session expired.",empty:"No accounts.",prev:"Previous",next:"Next",refresh:"Refresh",verified:"Verified",unverified:"Unverified",protected:"Administrator",revoke:"End sessions",confirm:"End all active sessions for this account? Signing in again will still be possible.",cancel:"Cancel",apply:"Confirm",success:"Sessions ended:",unknown:"Could not confirm the outcome. Do not retry automatically.",note:"Preview only. This signs the account out, not a ban."}
} as const;
export default function AdminAccountsPanel({api,session,lang}:{api:string;session:string;lang:"ru"|"uz"|"en"}){
 const t=copy[lang],base=api.replace(/\/$/,"")+"/api/admin/accounts";
 const [history,setHistory]=useState<(string|null)[]>([null]);
 const cursor=history[history.length-1];
 const [page,setPage]=useState<AccountPage|null>(null);
 const [status,setStatus]=useState<"loading"|"ready"|"error"|"denied">("loading");
 const [revision,setRevision]=useState(0);
 const [selected,setSelected]=useState<string|null>(null);
 const [busy,setBusy]=useState(false);
 const [notice,setNotice]=useState<{kind:"success"|"unknown";count?:number}|null>(null);
 const mutation=useRef<AbortController|null>(null);
 useEffect(()=>()=>{mutation.current?.abort();mutation.current=null;},[base,session]);
 useEffect(()=>{
  const controller=new AbortController();
  setPage(null);setStatus("loading");setSelected(null);
  const query=new URLSearchParams({limit:"20"});
  if(cursor)query.set("after",cursor);
  fetch(base+"?"+query,{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",signal:controller.signal})
   .then(async r=>{
    if(controller.signal.aborted)return;
    if(r.status===401||r.status===403){setStatus("denied");return;}
    if(!r.ok)throw Error("Unavailable");
    const result=parseAccountPage(await r.json(),cursor);
    if(!controller.signal.aborted){setPage(result);setStatus("ready");}
   }).catch(()=>{if(!controller.signal.aborted)setStatus("error");});
  return ()=>controller.abort();
 },[base,session,cursor,revision]);
 function move(next:(string|null)[]){setPage(null);setStatus("loading");setSelected(null);setNotice(null);setHistory(next);}
 async function revoke(){
  const target=page?.items.find(item=>item.id===selected&&!item.protected);
  if(!target||mutation.current||status!=="ready")return;
  const controller=new AbortController();mutation.current=controller;setBusy(true);setNotice(null);
  try{
   const r=await fetch(base+"/"+encodeURIComponent(target.id)+"/revoke-sessions",{method:"POST",headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",signal:controller.signal});
   if(controller.signal.aborted)return;
   if(r.status===401||r.status===403){setPage(null);setStatus("denied");return;}
   if(!r.ok)throw Error("Unavailable");
   const count=parseRevocation(await r.json());
   if(!controller.signal.aborted)setNotice({kind:"success",count});
  }catch{if(!controller.signal.aborted)setNotice({kind:"unknown"});}
  finally{if(mutation.current===controller){mutation.current=null;setBusy(false);setSelected(null);}}
 }
 return <section className="admin-accounts-panel" aria-busy={busy||status==="loading"}>
  <h3>{t.title}</h3><p>{t.note}</p>
  <button type="button" className="secondary-button" disabled={busy||status==="loading"} onClick={()=>{setPage(null);setStatus("loading");setSelected(null);setNotice(null);setRevision(n=>n+1);}}>{t.refresh}</button>
  {status!=="ready"&&<p role={status==="loading"?"status":"alert"}>{t[status]}</p>}
  {notice&&<p role={notice.kind==="success"?"status":"alert"}>{notice.kind==="success"?t.success+" "+notice.count:t.unknown}</p>}
  {status==="ready"&&page&&<>
   {!page.items.length&&<p role="status">{t.empty}</p>}
   <div className="admin-accounts-list">{page.items.map(item=><article key={item.id}>
    <strong>{item.id}</strong><small><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleDateString(lang)}</time> · {item.verified?t.verified:t.unverified}</small>
    {item.protected?<small>{t.protected}</small>:<button type="button" className="secondary-button" disabled={busy||selected!==null} onClick={()=>{setNotice(null);setSelected(item.id);}}>{t.revoke}</button>}
    {selected===item.id&&!item.protected&&<div className="admin-account-confirm"><p>{t.confirm}</p><div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={busy} onClick={()=>setSelected(null)}>{t.cancel}</button><button type="button" className="secondary-button" disabled={busy} onClick={()=>void revoke()}>{busy?t.loading:t.apply}</button></div></div>}
   </article>)}</div>
   <div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={busy||history.length===1||selected!==null} onClick={()=>move(history.slice(0,-1))}>{t.prev}</button><span aria-live="polite">{history.length}</span><button type="button" className="secondary-button" disabled={busy||!page.next_cursor||selected!==null} onClick={()=>{if(page.next_cursor)move([...history,page.next_cursor]);}}>{t.next}</button></div>
  </>}
 </section>;
}
