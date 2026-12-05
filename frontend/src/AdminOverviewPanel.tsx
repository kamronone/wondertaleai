import AdminOperationsPanel from "./AdminOperationsPanel";
import {lazy,Suspense} from "react";
const TelegramAdminPanel=lazy(()=>import("./TelegramAdminPanel"));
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
 const [section,setSection]=useState<"summary"|"operations"|"usage"|"review"|"accounts"|"telegram">("summary");
 const names={ru:{summary:"Обзор",operations:"Система",usage:"AI и расходы",review:"Модерация",accounts:"Аккаунты",telegram:"Telegram"},uz:{summary:"Umumiy",operations:"Tizim",usage:"AI va xarajatlar",review:"Tekşiruv",accounts:"Akkauntlar",telegram:"Telegram"},en:{summary:"Overview",operations:"System",usage:"AI and costs",review:"Review",accounts:"Accounts",telegram:"Telegram"}}[lang];
 const sections=(["summary","operations","usage","review","accounts","telegram"] as const).filter(key=>key==="summary"||(key==="operations"&&import.meta.env.VITE_ENABLE_ADMIN_OPERATIONS==="true")||(key==="usage"&&import.meta.env.VITE_ENABLE_ADMIN_AI_USAGE==="true")||(key==="review"&&import.meta.env.VITE_ENABLE_ADMIN_REVIEW==="true")||(key==="accounts"&&import.meta.env.VITE_ENABLE_ADMIN_ACCOUNTS==="true")||(key==="telegram"&&import.meta.env.VITE_ENABLE_TELEGRAM_ADMIN==="true"));
 useEffect(()=>{
  if(!open)return;
  const controller=new AbortController();
  setData(null);setFinance(false);setStatus("loading");
  const timer=window.setTimeout(()=>{controller.abort();setStatus("unavailable");},15000);
  fetch(api.replace(/\/$/,"")+"/api/admin/overview",{
   headers:{Authorization:"Bearer "+session},cache:"no-store",signal:controller.signal,redirect:"error",credentials:"omit"
  }).then(async response=>{
   if(controller.signal.aborted)return;
   if(response.status===401||response.status===403){setStatus("denied");return;}
   if(response.status===429){setStatus("limited");return;}
   if(!response.ok)throw Error("Unavailable");
   const next=parseAdminOverview(await response.json());
   if(!controller.signal.aborted){setData(next);setStatus("ready");}
  }).catch(()=>{if(!controller.signal.aborted)setStatus("unavailable");}).finally(()=>window.clearTimeout(timer));
  return ()=>{window.clearTimeout(timer);controller.abort();};
 },[api,session,open,revision]);
 function close(){setSection("summary");setOpen(false);setData(null);setFinance(false);setStatus("loading");}
 function refresh(){setData(null);setFinance(false);setStatus("loading");setRevision(n=>n+1);}
 const format=(n:number)=>new Intl.NumberFormat(lang==="uz"?"uz-UZ":lang==="ru"?"ru-RU":"en-US").format(n);
 return <section className="admin-overview-panel">
  <header className="admin-overview-header"><h2>{t.title}</h2>{status==="ready"&&data&&<span className="admin-preview-tag">Preview</span>}</header>
  {!open?<button type="button" className="secondary-button" onClick={()=>setOpen(true)}>{t.open}</button>:<>
   <div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={status==="loading"} onClick={refresh}>{t.refresh}</button><button type="button" className="secondary-button" onClick={close}>{t.close}</button></div>
   {status!=="ready"&&<p role={status==="loading"?"status":"alert"}>{t[status]}</p>}
   {status==="ready"&&data&&<>
    <p className="admin-overview-scope">{t.scope}</p>
    <nav className="admin-overview-nav" aria-label={t.title}>{sections.map(key=><button key={key} type="button" aria-pressed={section===key} onClick={()=>setSection(key)}>{names[key]}</button>)}</nav>
    {section==="summary"&&<>
    <dl className="admin-overview-grid">{([[t.accounts,data.accounts.total],[t.verified,data.accounts.verified],[t.books,data.books.total]] as const).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{format(value)}</dd></div>)}</dl>
    {(["text","illustrations"] as const).map(kind=><section key={kind}><h3>{kind==="text"?t.text:t.images}</h3><dl className="admin-overview-grid">{(["total","queued","processing","completed","needs_review","other"] as const).map(field=><div key={field}><dt>{t[field]}</dt><dd>{format(data.jobs[kind][field])}</dd></div>)}</dl></section>)}
    </>}
    {section==="operations"&&import.meta.env.VITE_ENABLE_ADMIN_OPERATIONS==="true"&&<AdminOperationsPanel api={api} session={session} lang={lang}/>}
    {section==="usage"&&import.meta.env.VITE_ENABLE_ADMIN_AI_USAGE==="true"&&<AdminUsagePanel api={api} session={session} lang={lang}/>}
    {section==="review"&&import.meta.env.VITE_ENABLE_ADMIN_REVIEW==="true"&&<AdminReviewPanel api={api} session={session} lang={lang}/>}
    {section==="telegram"&&import.meta.env.VITE_ENABLE_TELEGRAM_ADMIN==="true"&&<Suspense fallback={<p role="status">{t.loading}</p>}><TelegramAdminPanel key={session} api={api} session={session} lang={lang}/></Suspense>}
    {section==="accounts"&&import.meta.env.VITE_ENABLE_ADMIN_ACCOUNTS==="true"&&<AdminAccountsPanel api={api} session={session} lang={lang}/>}
    {section==="summary"&&import.meta.env.VITE_ENABLE_BILLING_ADMIN_ANALYTICS==="true"&&<><button type="button" className="secondary-button" aria-expanded={finance} onClick={()=>setFinance(v=>!v)}>{t.finance}</button>{finance&&<BillingDashboard api={api} token={session} demo={false}/>}</>}
   </>}
  </>}
 </section>;
}
