import {useEffect,useState} from "react";
import {parseAdminUsage,type AdminUsage} from "./admin_usage";
const copy={
 ru:{title:"Расходы и лимиты AI",refresh:"Обновить",loading:"Загрузка…",denied:"Доступ запрещён.",error:"Данные недоступны.",note:"Лимиты конфигурации за день UTC, не гарантия доступности генерации.",stories:"Квота сказок",text:"Попытки генерации текста",images:"Квота иллюстраций",photo:"Резерв бюджета фото",confirmed:"Подтверждённые расходы на иллюстрации",unknown:"Неизвестный результат списания",unreviewed:"Завершённые задачи без сверки",total:"Общие расходы провайдера",unavailable:"Нет данных",reviewNote:"Сумма только по сохранённым записям ручной сверки за всё время. Резерв не является расходом."},
 uz:{title:"AI xarajatlari va limitlari",refresh:"Yangilaş",loading:"Yuklanmoqda…",denied:"Ruxsat yöq.",error:"Ma’lumot mavjud emas.",note:"UTC kunlik sozlama limitlari. Generatsiya kafolatlanmaydi.",stories:"Ertak kvotasi",text:"Matn yaratiş urinişlari",images:"Rasm kvotasi",photo:"Foto budjet zaxirasi",confirmed:"Tasdiqlangan rasm xarajatlari",unknown:"Noma’lum tölov natijasi",unreviewed:"Tekşirilmagan yakuniy vazifalar",total:"Provayder jami xarajatlari",unavailable:"Ma’lumot yöq",reviewNote:"Faqat saqlangan tekşiruv yozuvlari böyiça. Zaxira xarajat emas."},
 en:{title:"AI costs and limits",refresh:"Refresh",loading:"Loading…",denied:"Access denied.",error:"Data unavailable.",note:"Configured UTC daily limits, not a guarantee of generation availability.",stories:"Story quota",text:"Text provider attempts",images:"Illustration quota",photo:"Photo budget reserved",confirmed:"Confirmed illustration charges",unknown:"Unknown charge outcomes",unreviewed:"Unreviewed terminal jobs",total:"Total provider costs",unavailable:"Unavailable",reviewNote:"All-time retained manual reconciliation records only. Reservations are not charges."}
} as const;
export default function AdminUsagePanel({api,session,lang}:{api:string;session:string;lang:"ru"|"uz"|"en"}){
 const t=copy[lang];
 const [data,setData]=useState<AdminUsage|null>(null),[state,setState]=useState<"loading"|"ready"|"denied"|"error">("loading"),[revision,setRevision]=useState(0);
 useEffect(()=>{
  const controller=new AbortController();setData(null);setState("loading");
  fetch(api.replace(/\/$/,"")+"/api/admin/ai-usage",{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",signal:controller.signal})
   .then(async r=>{if(controller.signal.aborted)return;if(r.status===401||r.status===403){setState("denied");return;}if(!r.ok)throw Error("Unavailable");const next=parseAdminUsage(await r.json());if(!controller.signal.aborted){setData(next);setState("ready");}})
   .catch(()=>{if(!controller.signal.aborted)setState("error");});
  return ()=>controller.abort();
 },[api,session,revision]);
 const usd=(n:number)=>new Intl.NumberFormat(lang,{style:"currency",currency:"USD",minimumFractionDigits:2,maximumFractionDigits:6}).format(n/1e6);
 const fmt=(q:{used:number;configured_cap:number})=>q.used+" / "+q.configured_cap;
 return <section className="admin-review-panel"><h3>{t.title}</h3><button type="button" className="secondary-button" disabled={state==="loading"} onClick={()=>{setData(null);setState("loading");setRevision(n=>n+1);}}>{t.refresh}</button>
  {state!=="ready"&&<p role={state==="loading"?"status":"alert"}>{t[state]}</p>}
  {state==="ready"&&data&&<><p>{data.day_utc} · {t.note}</p><dl className="admin-overview-grid">{([[t.stories,fmt(data.stories)],[t.text,fmt(data.text_attempts)],[t.images,fmt(data.illustrations)],[t.photo,usd(data.photo_budget.reserved_micro_usd)+" / "+usd(data.photo_budget.configured_cap_micro_usd)]] as const).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
   <p>{t.reviewNote}</p><dl className="admin-overview-grid">{([[t.confirmed,usd(data.image_charge_reviews.confirmed_micro_usd)],[t.unknown,data.image_charge_reviews.unknown],[t.unreviewed,data.image_charge_reviews.unreviewed_terminal],[t.total,t.unavailable]] as const).map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl></>}
 </section>;
}
