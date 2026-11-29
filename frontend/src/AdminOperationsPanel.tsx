import {useEffect,useState} from "react";
import {parseOpsStatus,parseOpsPage,type OpsStatus,type OpsPage} from "./admin_operations";
const copy={
 ru:{title:"Состояние системы",events:"Журнал завершения сессий",refresh:"Обновить",loading:"Загрузка…",error:"Данные недоступны.",denied:"Доступ запрещён.",api:"API и база данных доступны на момент проверки",text:"Генерация текста (настройка)",images:"Worker иллюстраций (настройка)",paused:"Остановка иллюстраций",unknown:"Неизвестно",on:"Включено",off:"Выключено",worker:"Состояние worker и AI-провайдера не проверено.",empty:"Записей пока нет.",unavailable:"Журнал ещё не инициализирован.",actor:"Администратор",target:"Аккаунт",affected:"Завершено сессий",prev:"Назад",next:"Далее"},
 uz:{title:"Tizim holati",events:"Sessiyalar jurnali",refresh:"Yangilaş",loading:"Yuklanmoqda…",error:"Ma’lumot mavjud emas.",denied:"Ruxsat yöq.",api:"Tekşiruv paytida API va baza mavjud",text:"Matn generatsiyasi (sozlama)",images:"Rasm worker (sozlama)",paused:"Rasmlarni töxtatiş",unknown:"Noma’lum",on:"Yoqilgan",off:"Öçirilgan",worker:"Worker va AI provayder holati tekşirilmagan.",empty:"Yozuvlar yöq.",unavailable:"Jurnal hali tayyor emas.",actor:"Administrator",target:"Akkaunt",affected:"Tugatilgan sessiyalar",prev:"Orqaga",next:"Keyingi"},
 en:{title:"System status",events:"Session revocation log",refresh:"Refresh",loading:"Loading…",error:"Data unavailable.",denied:"Access denied.",api:"API and database reachable at check time",text:"Text generation (configuration)",images:"Illustration worker (configuration)",paused:"Illustration pause",unknown:"Unknown",on:"Enabled",off:"Disabled",worker:"Worker and AI provider health have not been checked.",empty:"No records yet.",unavailable:"Log is not initialized.",actor:"Administrator",target:"Account",affected:"Sessions ended",prev:"Previous",next:"Next"}
} as const;
export default function AdminOperationsPanel({api,session,lang}:{api:string;session:string;lang:"ru"|"uz"|"en"}){
 const t=copy[lang],base=api.replace(/\/$/,"")+"/api/admin/operations/";
 const [status,setStatus]=useState<OpsStatus|null>(null),[page,setPage]=useState<OpsPage|null>(null);
 const [healthState,setHealthState]=useState<"loading"|"ready"|"error"|"denied">("loading"),[eventState,setEventState]=useState<"loading"|"ready"|"error"|"denied">("loading");
 const [revision,setRevision]=useState(0),[history,setHistory]=useState<(string|null)[]>([null]);
 const cursor=history[history.length-1];
 useEffect(()=>{
  const c=new AbortController();setStatus(null);setHealthState("loading");
  fetch(base+"status",{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",signal:c.signal})
  .then(async r=>{if(c.signal.aborted)return;if(r.status===401||r.status===403){setHealthState("denied");return;}if(!r.ok)throw Error("Unavailable");const v=parseOpsStatus(await r.json());if(!c.signal.aborted){setStatus(v);setHealthState("ready");}}).catch(()=>{if(!c.signal.aborted)setHealthState("error");});
  return ()=>c.abort();
 },[base,session,revision]);
 useEffect(()=>{
  const c=new AbortController();setPage(null);setEventState("loading");
  const q=new URLSearchParams({limit:"20"});if(cursor)q.set("before",cursor);
  fetch(base+"events?"+q,{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",signal:c.signal})
  .then(async r=>{if(c.signal.aborted)return;if(r.status===401||r.status===403){setEventState("denied");return;}if(!r.ok)throw Error("Unavailable");const v=parseOpsPage(await r.json(),cursor);if(!c.signal.aborted){setPage(v);setEventState("ready");}}).catch(()=>{if(!c.signal.aborted)setEventState("error");});
  return ()=>c.abort();
 },[base,session,cursor,revision]);
 function move(next:(string|null)[]){setPage(null);setEventState("loading");setHistory(next);}
 const flag=(v:boolean|null)=>v===null?t.unknown:v?t.on:t.off;
 const format=(s:string)=>new Date(s).toLocaleString(lang);
 return <section className="admin-review-panel">
  <h3>{t.title}</h3><button type="button" className="secondary-button" disabled={healthState==="loading"||eventState==="loading"} onClick={()=>{setStatus(null);setHealthState("loading");move([null]);setRevision(n=>n+1);}}>{t.refresh}</button>
  {healthState!=="ready"&&<p role={healthState==="loading"?"status":"alert"}>{t[healthState]}</p>}
  {healthState==="ready"&&status&&<><p role="status">{t.api} · <time dateTime={status.checked_at}>{format(status.checked_at)}</time></p><dl className="admin-overview-grid">{([[t.text,flag(status.text_enabled_in_config)],[t.images,flag(status.image_worker_enabled_in_config)],[t.paused,flag(status.illustrations_paused)]] as const).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl><p>{t.worker}</p></>}
  <h3>{t.events}</h3>
  {eventState!=="ready"&&<p role={eventState==="loading"?"status":"alert"}>{t[eventState]}</p>}
  {eventState==="ready"&&page&&<>{!page.available?<p>{t.unavailable}</p>:<>
   {!page.items.length&&<p>{t.empty}</p>}
   <div className="admin-accounts-list">{page.items.map(item=><article key={item.id}><strong>#{item.id} · {t.affected}: {item.affected}</strong><small>{t.actor}: {item.actor_id??t.unknown}</small><small>{t.target}: {item.target_id??t.unknown}</small><small><time dateTime={item.created_at}>{format(item.created_at)}</time></small></article>)}</div>
   <div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={history.length===1} onClick={()=>move(history.slice(0,-1))}>{t.prev}</button><button type="button" className="secondary-button" disabled={!page.next_cursor} onClick={()=>{if(page.next_cursor)move([...history,page.next_cursor]);}}>{t.next}</button></div>
  </>}</>}
 </section>;
}
