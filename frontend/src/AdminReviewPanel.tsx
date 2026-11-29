import {useEffect,useState} from "react";
import {parseReviewPage,type ReviewPage,type ReviewKind} from "./admin_review";
const copy={
 ru:{title:"Очередь проверки AI",note:"Служебные задачи, требующие проверки. Это не заключение о безопасности контента. Одобрение и повторная генерация отключены.",text:"Сказки",illustrations:"Иллюстрации",refresh:"Обновить",prev:"Назад",next:"Далее",loading:"Загрузка…",denied:"Доступ запрещён или сессия истекла.",error:"Очередь недоступна.",empty:"Нет задач для проверки.",created:"Создана",completed:"Последняя обработка",unknown:"Нет данных",review:"Требует проверки"},
 uz:{title:"AI tekşiruv navbati",note:"Tekşiruv talab qiladigan xizmat vazifalari. Bu kontent xavfsizligi xulosasi emas. Tasdiqlaş va qayta yaratiş öçirilgan.",text:"Ertaklar",illustrations:"Rasmlar",refresh:"Yangilaş",prev:"Orqaga",next:"Keyingi",loading:"Yuklanmoqda…",denied:"Ruxsat yöq yoki sessiya tugagan.",error:"Navbat mavjud emas.",empty:"Tekşiruv uçun vazifalar yöq.",created:"Yaratilgan",completed:"Oxirgi işlov",unknown:"Ma’lumot yöq",review:"Tekşiruv kerak"},
 en:{title:"AI review queue",note:"Operational jobs requiring review, not a content safety verdict. Approval and regeneration are disabled.",text:"Stories",illustrations:"Illustrations",refresh:"Refresh",prev:"Previous",next:"Next",loading:"Loading…",denied:"Access denied or session expired.",error:"Review queue unavailable.",empty:"No jobs require review.",created:"Created",completed:"Last processing",unknown:"Unavailable",review:"Needs review"}
} as const;
export default function AdminReviewPanel({api,session,lang}:{api:string;session:string;lang:"ru"|"uz"|"en"}){
 const t=copy[lang];
 const [kind,setKind]=useState<ReviewKind>("text");
 const [history,setHistory]=useState<(string|null)[]>([null]);
 const cursor=history[history.length-1];
 const [page,setPage]=useState<ReviewPage|null>(null);
 const [status,setStatus]=useState<"loading"|"ready"|"denied"|"error">("loading");
 const [revision,setRevision]=useState(0);
 useEffect(()=>{
  const controller=new AbortController();
  setPage(null);setStatus("loading");
  const query=new URLSearchParams({kind,limit:"20"});
  if(cursor)query.set("after",cursor);
  fetch(api.replace(/\/$/,"")+"/api/admin/review/jobs?"+query,{
   headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",signal:controller.signal
  }).then(async r=>{
   if(controller.signal.aborted)return;
   if(r.status===401||r.status===403){setStatus("denied");return;}
   if(!r.ok)throw Error("Unavailable");
   const value=parseReviewPage(await r.json(),kind,cursor);
   if(!controller.signal.aborted){setPage(value);setStatus("ready");}
  }).catch(()=>{if(!controller.signal.aborted)setStatus("error");});
  return ()=>controller.abort();
 },[api,session,kind,cursor,revision]);
 function reset(){setPage(null);setStatus("loading");}
 function move(next:(string|null)[]){reset();setHistory(next);}
 function change(next:ReviewKind){if(next===kind)return;reset();setHistory([null]);setKind(next);}
 const format=(s:string)=>new Date(s).toLocaleString(lang);
 return <section className="admin-review-panel" aria-busy={status==="loading"}>
  <h3>{t.title}</h3><p>{t.note}</p>
  <div className="admin-overview-actions" role="group" aria-label={t.title}>
   {(["text","illustrations"] as const).map(value=><button key={value} type="button" className="secondary-button" aria-pressed={kind===value} onClick={()=>change(value)}>{t[value]}</button>)}
   <button type="button" className="secondary-button" disabled={status==="loading"} onClick={()=>{reset();setRevision(n=>n+1);}}>{t.refresh}</button>
  </div>
  {status!=="ready"&&<p role={status==="loading"?"status":"alert"}>{t[status]}</p>}
  {status==="ready"&&page&&<>
   {!page.items.length&&<p role="status">{t.empty}</p>}
   <div className="admin-accounts-list">{page.items.map(item=><article key={item.id}>
    <strong>{item.id}</strong><span className="admin-review-status">{t.review}</span>
    <small>{t.created}: <time dateTime={item.created_at}>{format(item.created_at)}</time></small>
    <small>{t.completed}: {item.completed_at?<time dateTime={item.completed_at}>{format(item.completed_at)}</time>:t.unknown}</small>
   </article>)}</div>
   <div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={history.length===1} onClick={()=>move(history.slice(0,-1))}>{t.prev}</button><span aria-live="polite">{history.length}</span><button type="button" className="secondary-button" disabled={!page.next_cursor} onClick={()=>{if(page.next_cursor)move([...history,page.next_cursor]);}}>{t.next}</button></div>
  </>}
 </section>;
}
