import TelegramBroadcastPanel from "./TelegramBroadcastPanel";
import {useEffect,useState} from "react";
import {metricGroups,parseTelegramOverview,type GroupId,type Overview} from "./telegram_admin_contract";
import type {Lang} from "./i18n";
const copy={
 ru:{title:"Telegram",scope:"Только база Preview. Показатели не содержат имён, email или ID чатов.",accounts:"Аккаунты",quests:"Квесты",kingdom:"Королевство",pet:"WonderPet",gifts:"WonderGift",tasks:"WonderTasks",notifications:"Уведомления",linked:"Привязано",created:"Создано",active:"Активно",attempts:"Попыток",perfect:"10/10",wallets:"Кошельки",unlocks:"Открытые предметы",players:"Игроки",actions:"Действия",received:"Получено",badges:"Значки",subscriptions:"Подписки",queued:"В очереди",claimed:"В обработке",sent:"Отправлено",uncertain:"Неизвестный результат",cancelled:"Отменено",bot:"Конфигурация бота",webhook:"Webhook в конфигурации",worker:"Состояние обработчика",yes:"Настроено",no:"Не настроено",unknown:"Не проверено",disabled:"Модуль отключён",loading:"Загрузка…",error:"Не удалось получить актуальные данные.",broadcast:"Рассылки",draft:"Черновик сообщения",broadcastNote:"Отправка отключена. Для рассылок требуется отдельная подписка взрослых получателей.",characters:"Символов",last:"Последняя проверка"},
 uz:{title:"Telegram",scope:"Faqat Preview bazasi. Körsatkiçlarda ism, email yoki çat ID yöq.",accounts:"Akkauntlar",quests:"Kvestlar",kingdom:"Qirollik",pet:"WonderPet",gifts:"WonderGift",tasks:"WonderTasks",notifications:"Xabarlar",linked:"Ulangan",created:"Yaratilgan",active:"Faol",attempts:"Urinişlar",perfect:"10/10",wallets:"Hamyonlar",unlocks:"Oçilgan buyumlar",players:"Öyinçilar",actions:"Amallar",received:"Qabul qilingan",badges:"Nişonlar",subscriptions:"Obunalar",queued:"Navbatda",claimed:"Jarayonda",sent:"Yuborilgan",uncertain:"Noma’lum natija",cancelled:"Bekor qilingan",bot:"Bot sozlamasi",webhook:"Webhook sozlamasi",worker:"Xizmat holati",yes:"Sozlangan",no:"Sozlanmagan",unknown:"Tekşirilmagan",disabled:"Modul öçirilgan",loading:"Yuklanmoqda…",error:"Joriy ma’lumotlarni olib bölmadi.",broadcast:"Ommaviy xabarlar",draft:"Xabar qoralamasi",broadcastNote:"Yuboriş öçirilgan. Voyaga yetgan oluvçilarning alohida obunasi kerak.",characters:"Belgilar",last:"Oxirgi tekşiruv"},
 en:{title:"Telegram",scope:"Preview database only. No names, email addresses or chat IDs.",accounts:"Accounts",quests:"Quests",kingdom:"Kingdom",pet:"WonderPet",gifts:"WonderGift",tasks:"WonderTasks",notifications:"Notifications",linked:"Linked",created:"Created",active:"Active",attempts:"Attempts",perfect:"10/10",wallets:"Wallets",unlocks:"Unlocked items",players:"Players",actions:"Actions",received:"Received",badges:"Badges",subscriptions:"Subscriptions",queued:"Queued",claimed:"Claimed",sent:"Sent",uncertain:"Uncertain",cancelled:"Cancelled",bot:"Bot configuration",webhook:"Webhook configuration",worker:"Worker health",yes:"Configured",no:"Not configured",unknown:"Not verified",disabled:"Module disabled",loading:"Loading…",error:"Unable to fetch current data.",broadcast:"Broadcasts",draft:"Message draft",broadcastNote:"Sending is disabled. Adult recipients need a separate broadcast opt-in.",characters:"Characters",last:"Last checked"}
} as const;
export default function TelegramAdminPanel({api,session,lang}:{api:string;session:string;lang:Lang}){
 const t=copy[lang], [data,setData]=useState<Overview|null>(null),[error,setError]=useState(false),[draft,setDraft]=useState("");
 useEffect(()=>{
  let disposed=false;
  let active:AbortController|null=null;
  async function refresh(){
   if(disposed||active||document.visibilityState!=="visible")return;
   const c=new AbortController();active=c;const timer=setTimeout(()=>c.abort(),10000);
   try{
    const res=await fetch(api.replace(/\/$/,"")+"/api/admin/telegram/overview",{headers:{Authorization:"Bearer "+session},cache:"no-store",signal:c.signal,redirect:"error",credentials:"omit"});
    if(!res.ok)throw Error("Unavailable");
    const next=parseTelegramOverview(await res.json());if(!next)throw Error("Invalid metrics");
    if(!disposed&&!c.signal.aborted){setData(next);setError(false);}
   }catch{if(!disposed){setData(null);setError(true);}}
   finally{clearTimeout(timer);if(active===c)active=null;}
  }
  void refresh();
  const interval=window.setInterval(()=>void refresh(),60000);
  const visible=()=>void refresh();document.addEventListener("visibilitychange",visible);
  return ()=>{disposed=true;active?.abort();window.clearInterval(interval);document.removeEventListener("visibilitychange",visible);};
 },[api,session]);
 const format=(n:number)=>new Intl.NumberFormat(lang==="uz"?"uz-UZ":lang).format(n);
 return <section aria-label={t.title}>
  <h3>{t.title}</h3><p className="admin-overview-scope">{t.scope}</p>
  {error?<p role="alert">{t.error}</p>:!data?<p role="status">{t.loading}</p>:<>
   <p className="admin-overview-scope">{t.last}: {new Date(data.checked_at).toLocaleString(lang==="uz"?"uz-UZ":lang)}</p>
   <dl className="admin-overview-grid">{([[t.bot,data.bot_configured?t.yes:t.no],[t.webhook,data.webhook_enabled?t.yes:t.no],[t.worker,t.unknown]] as const).map(([label,value])=><div key={label}><dt>{label}</dt><dd style={{fontSize:"13px"}}>{value}</dd></div>)}</dl>
   {Object.entries(metricGroups).map(([key,fields])=>{
    const g=data.groups[key as GroupId];
    return <section key={key}><h3>{t[key as GroupId]}</h3>{!g.enabled?<p>{t.disabled}</p>:<dl className="admin-overview-grid">{fields.map(field=><div key={field}><dt>{t[field as keyof typeof t]}</dt><dd>{format(g.counts![field])}</dd></div>)}</dl>}</section>;
   })}
   {import.meta.env.VITE_ENABLE_TELEGRAM_BROADCASTS==="true"?<TelegramBroadcastPanel api={api} session={session} lang={lang}/>:<section><h3>{t.broadcast}</h3><p>{t.broadcastNote}</p><label style={{display:"grid",gap:6}}>{t.draft}<textarea maxLength={1000} rows={4} value={draft} onChange={e=>setDraft(e.target.value)} style={{width:"100%",boxSizing:"border-box",fontSize:"16px"}}/></label><small>{t.characters}: {draft.length}/1000</small>{draft&&<p style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{draft}</p>}</section>}
  </>}
 </section>;
}
