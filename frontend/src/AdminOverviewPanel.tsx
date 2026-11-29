import AdminOperationsPanel from "./AdminOperationsPanel";
import AdminUsagePanel from "./AdminUsagePanel";
import AdminReviewPanel from "./AdminReviewPanel";
import AdminAccountsPanel from "./AdminAccountsPanel";
import {useEffect,useState} from "react";
import {parseAdminOverview,type AdminOverview} from "./admin_overview";
import BillingDashboard from "./BillingDashboard";
import "./admin-overview.css";

const labels={
 ru:{title:"Панель администратора",open:"Проверить доступ",refresh:"Обновить",close:"Закрыть",loading:"Загрузка статистики…",denied:"Доступ запрещён или сессия истекла.",unavailable:"Статистика временно недоступна.",limited:"Слишком много запросов. Повторите позже.",scope:"Реальные показатели базы Preview, не Production.",accounts:"Аккаунты",verified:"Подтверждены",books:"Книги",text:"Генерация сказок",images:"Иллюстрации",total:"Всего",queued:"В очереди",processing:"В работе",completed:"Завершены",needs_review:"На проверке",other:"Другие статусы",finance:"Тестовая финансовая аналитика"},
 uz:{title:"Administrator paneli",open:"Ruxsatni tekşiriş",refresh:"Yangilaş",close:"Yopiş",loading:"Statistika yuklanmoqda…",denied:"Ruxsat yöq yoki sessiya tugagan.",unavailable:"Statistika vaqtinça mavjud emas.",limited:"Sörovlar juda köp. Keyinroq urinib köring.",scope:"Preview bazasining haqiqiy körsatkiçlari, Production emas.",accounts:"Akkauntlar",verified:"Tasdiqlangan",books:"Kitoblar",text:"Ertak yaratış",images:"Rasmlar",total:"Jami",queued:"Navbatda",processing:"Jarayonda",completed:"Yakunlangan",needs_review:"Tekşiruvda",other:"Boşqa holatlar",finance:"Sinov moliyaviy tahlili"},
 en:{title:"Admin dashboard",open:"Check access",refresh:"Refresh",close:"Close",loading:"Loading statistics…",denied:"Access denied or session expired.",unavailable:"Statistics are temporarily unavailable.",limited:"Too many requests. Try again later.",scope:"Actual Preview database metrics, not Production.",accounts:"Accounts",verified:"Verified",books:"Books",text:"Story generation",images:"Illustrations",total:"Total",queued:"Queued",processing:"Processing",completed:"Completed",needs_review:"Needs review",other:"Other states",finance:"Sandbox financial analytics"}
} as const;

export default function AdminOverviewPanel({api,session,lang}:{api:string;session:string;lang:"ru"|"uz"|"en"}){
 const t=labels[lang];
 const [open,setOpen]=useState(false);
 const [revision,setRevision]=useState(0);
 const [data,setData]=useState<AdminOverview|null>(null);
 const [status,setStatus]=useState<"loading"|"ready"|"denied"|"unavailable"|"limited">("loading");
 const [finance,setFinance]=useState(false);
 useEffect(()=>{
  if(!open)return;
  const controller=new AbortController();
  setData(null);setFinance(false);setStatus("loading");
  fetch(api.replace(/\/$/,"")+"/api/admin/overview",{
   headers:{Authorization:"Bearer "+session},cache:"no-store",signal:controller.signal,redirect:"error"
  }).then(async response=>{
   if(controller.signal.aborted)return;
   if(response.status===401||response.status===403){setStatus("denied");return;}
   if(response.status===429){setStatus("limited");return;}
   if(!response.ok)throw Error("Unavailable");
   const next=parseAdminOverview(await response.json());
   if(!controller.signal.aborted){setData(next);setStatus("ready");}
  }).catch(()=>{if(!controller.signal.aborted)setStatus("unavailable");});
  return ()=>controller.abort();
 },[api,session,open,revision]);
 function close(){setOpen(false);setData(null);setFinance(false);setStatus("loading");}
 function refresh(){setData(null);setFinance(false);setStatus("loading");setRevision(n=>n+1);}
 const format=(n:number)=>new Intl.NumberFormat(lang==="uz"?"uz-UZ":lang==="ru"?"ru-RU":"en-US").format(n);
 return <section className="admin-overview-panel">
  <h2>{t.title}</h2>
  {!open?<button type="button" className="secondary-button" onClick={()=>setOpen(true)}>{t.open}</button>:<>
   <div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={status==="loading"} onClick={refresh}>{t.refresh}</button><button type="button" className="secondary-button" onClick={close}>{t.close}</button></div>
   {status!=="ready"&&<p role={status==="loading"?"status":"alert"}>{t[status]}</p>}
   {status==="ready"&&data&&<>
    <p>{t.scope}</p>
    <dl className="admin-overview-grid">{([[t.accounts,data.accounts.total],[t.verified,data.accounts.verified],[t.books,data.books.total]] as const).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{format(value)}</dd></div>)}</dl>
    {(["text","illustrations"] as const).map(kind=><section key={kind}><h3>{kind==="text"?t.text:t.images}</h3><dl className="admin-overview-grid">{(["total","queued","processing","completed","needs_review","other"] as const).map(field=><div key={field}><dt>{t[field]}</dt><dd>{format(data.jobs[kind][field])}</dd></div>)}</dl></section>)}
    {import.meta.env.VITE_ENABLE_ADMIN_OPERATIONS==="true"&&<AdminOperationsPanel api={api} session={session} lang={lang}/>}
    {import.meta.env.VITE_ENABLE_ADMIN_AI_USAGE==="true"&&<AdminUsagePanel api={api} session={session} lang={lang}/>}
    {import.meta.env.VITE_ENABLE_ADMIN_REVIEW==="true"&&<AdminReviewPanel api={api} session={session} lang={lang}/>}
    {import.meta.env.VITE_ENABLE_ADMIN_ACCOUNTS==="true"&&<AdminAccountsPanel api={api} session={session} lang={lang}/>}
    {import.meta.env.VITE_ENABLE_BILLING_ADMIN_ANALYTICS==="true"&&<><button type="button" className="secondary-button" aria-expanded={finance} onClick={()=>setFinance(v=>!v)}>{t.finance}</button>{finance&&<BillingDashboard api={api} token={session} demo={false}/>}</>}
   </>}
  </>}
 </section>;
}
