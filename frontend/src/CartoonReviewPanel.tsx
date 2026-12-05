import {useEffect,useRef,useState} from "react";
import {parseCartoonReview,parseCartoonReviews,type CartoonReview} from "./cartoon_review";
import "./personal-book-status.css";
import CartoonFilmLibrary from "./CartoonFilmLibrary";
const copy={
 ru:{title:"Подготовка AI-мультфильма",note:"Локальный режим проверки. Создаёт заявку, не видео. Создание заявки не списывает и не резервирует средства.",book:"Книга",choose:"Выберите книгу",style:"Стиль",storybook:"Сказочный",watercolor:"Акварель",pencil:"Карандаш",duration:"Секунд на сцену",total:"Длительность, сек.",prepare:"Подготовить заявку",refresh:"Обновить",cancel:"Отменить заявку",pending_review:"Ожидает проверки",cancelled:"Отменена",reserved:"Резерв оператора USD",estimate:"Оценка USD",unconfigured:"Тариф или лимит не задан",within_limit:"В пределах расчётного лимита",exceeds_limit:"Выше расчётного лимита",loading:"Загрузка…",error:"Не удалось подтвердить операцию. Обновите список.",empty:"Заявок нет.",unknown:"Нет данных"},
 uz:{title:"AI multfilm tayyorlaş",note:"Mahalliy tekşiruv. Video emas, ariza yaratiladi. Ariza yaratiş mablağni yeçmaydi va zaxiralamaydi.",book:"Kitob",choose:"Kitobni tanlang",style:"Uslub",storybook:"Ertak uslubi",watercolor:"Akvarel",pencil:"Qalam",duration:"Sahna soniyasi",total:"Davomiyligi, soniya",prepare:"Arizani tayyorlaş",refresh:"Yangilaş",cancel:"Arizani bekor qiliş",pending_review:"Tekşiruv kutilmoqda",cancelled:"Bekor qilingan",reserved:"Operator zaxirasi USD",estimate:"Taxmin USD",unconfigured:"Tarif yoki limit belgilanmagan",within_limit:"Hisoblangan limit içinde",exceeds_limit:"Hisoblangan limitdan yuqori",loading:"Yuklanmoqda…",error:"Amal tasdiqlanmadi. Röyxatni yangilang.",empty:"Arizalar yöq.",unknown:"Ma’lumot yöq"},
 en:{title:"AI cartoon preparation",note:"Local review only. Creates a request, not a video. Preparing a request does not charge or reserve funds.",book:"Book",choose:"Select a book",style:"Style",storybook:"Storybook",watercolor:"Watercolor",pencil:"Pencil",duration:"Seconds per scene",total:"Duration, seconds",prepare:"Prepare request",refresh:"Refresh",cancel:"Cancel request",pending_review:"Pending review",cancelled:"Cancelled",reserved:"Operator reservation USD",estimate:"Estimate USD",unconfigured:"Rate or limit not configured",within_limit:"Within estimated limit",exceeds_limit:"Above estimated limit",loading:"Loading…",error:"Could not confirm operation. Refresh the list.",empty:"No requests.",unknown:"Unavailable"}
} as const;
export default function CartoonReviewPanel({api,session,lang,books}:{api:string;session:string;lang:"ru"|"uz"|"en";books:readonly {id:string;title:string;pages:readonly unknown[]}[]}){
 const t=copy[lang],eligible=books.filter(b=>[8,12,20].includes(b.pages.length));
 const [book,setBook]=useState(""),[style,setStyle]=useState("storybook"),[seconds,setSeconds]=useState(6);
 const [rows,setRows]=useState<CartoonReview[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(false);
 const active=useRef<AbortController|null>(null);
 const chosen=eligible.find(b=>b.id===book);
 const base=api.replace(/\/$/,"")+"/api/books/cartoon-review";
 async function perform(method:"GET"|"POST"|"DELETE",id?:string){
  if(active.current)return;
  const controller=new AbortController();active.current=controller;setBusy(true);setError(false);
  try{
   const url=new URL(api);
   if(!["localhost","127.0.0.1","[::1]"].includes(url.hostname)||url.username||url.password||!["http:","https:"].includes(url.protocol))throw Error("Local API required");
   const options={headers:{Authorization:"Bearer "+session,"Content-Type":"application/json"},cache:"no-store" as const,redirect:"error" as const,credentials:"omit" as const,signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])};
   if(method!=="GET"){
    const response=await fetch(base+(id?"/"+encodeURIComponent(id):""),{...options,method,...(method==="POST"?{body:JSON.stringify({book_id:book,style,clip_seconds:seconds})}:{})});
    if(method==="POST"){if(response.status!==202)throw Error("Unavailable");parseCartoonReview(await response.json());}
    else if(response.status!==204)throw Error("Unavailable");
   }
   const response=await fetch(base,options);
   if(!response.ok)throw Error("Unavailable");
   const result=parseCartoonReviews(await response.json());
   if(!controller.signal.aborted)setRows(result);
  }catch{if(!controller.signal.aborted){setRows([]);setError(true);}}
  finally{if(active.current===controller){active.current=null;setBusy(false);}}
 }
 useEffect(()=>{setRows([]);setBusy(false);void perform("GET");return ()=>{active.current?.abort();active.current=null;};},[api,session]);
 const usd=(n:number|null)=>n===null?t.unknown:new Intl.NumberFormat(lang,{style:"currency",currency:"USD",minimumFractionDigits:2,maximumFractionDigits:6}).format(n/1e6);
 return <section className="personal-book-status" aria-busy={busy}><h3>{t.title}</h3><p>{t.note}</p>
 <label>{t.book}<select disabled={busy} value={book} onChange={e=>setBook(e.target.value)}><option value="">{t.choose}</option>{eligible.map(b=><option key={b.id} value={b.id}>{b.title}</option>)}</select></label>
 <div className="personal-book-options"><label>{t.style}<select disabled={busy} value={style} onChange={e=>setStyle(e.target.value)}>{(["storybook","watercolor","pencil"] as const).map(s=><option key={s} value={s}>{t[s]}</option>)}</select></label><label>{t.duration}<select disabled={busy} value={seconds} onChange={e=>setSeconds(Number(e.target.value))}>{[4,6,8].map(n=><option key={n} value={n}>{n}</option>)}</select></label></div>
 {chosen&&<p>{t.total}: {chosen.pages.length*seconds}</p>}
 <div className="admin-overview-actions"><button type="button" className="secondary-button" disabled={busy||!chosen} onClick={()=>void perform("POST")}>{t.prepare}</button><button type="button" className="secondary-button" disabled={busy} onClick={()=>void perform("GET")}>{t.refresh}</button></div>
 {busy&&<p role="status">{t.loading}</p>}{error&&<p role="alert">{t.error}</p>}{!busy&&!error&&!rows.length&&<p>{t.empty}</p>}
 <div className="personal-book-pages">{rows.map(r=><div key={r.id}><strong>{eligible.find(b=>b.id===r.book_id)?.title??t.book}</strong><small>{t[r.status]} · {t.total}: {r.duration_seconds}</small><small>{t.estimate}: {usd(r.estimated_micro_usd)}</small><small>{t[r.estimate_state]}</small>{r.reserved_micro_usd!==null&&<small>{t.reserved}: {usd(r.reserved_micro_usd)}</small>}{r.status==="pending_review"&&<button type="button" className="secondary-button" disabled={busy} onClick={()=>void perform("DELETE",r.id)}>{t.cancel}</button>}</div>)}</div>
 {import.meta.env.VITE_ENABLE_DEV_CARTOON_FILM_LIBRARY==="true"&&<CartoonFilmLibrary key={rows.map(r=>r.id+":"+r.status).join("|")} api={api} session={session} lang={lang} books={books}/>}
 </section>;
}
