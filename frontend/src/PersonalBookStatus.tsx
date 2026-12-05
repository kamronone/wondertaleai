import {useEffect,useState,useRef} from "react";
import {parseBookReadiness,type BookReadiness} from "./personal_book_status";
import "./personal-book-status.css";
const copy={
 ru:{title:"Персональные иллюстрации",note:"Локальная проверка готовности. Не загружает фото и не запускает AI. Настройки должны совпадать с подготовленным оператором образом.",book:"Книга",style:"Стиль",hero:"Роль героя",choose:"Выберите книгу",storybook:"Сказочный",watercolor:"Акварель",pencil:"Карандаш",explorer:"Путешественник",astronaut:"Космонавт",check:"Проверить готовность",loading:"Проверка…",error:"Нет доступных данных. Проверьте разрешения, срок действия фото и настройки локального режима.",ready:"Готово",not_requested:"Не запрошено",pending_review:"Ожидает проверки",needs_review:"Требует проверки",snapshot:"Состояние на момент проверки",page:"Страница"},
 uz:{title:"Şaxsiy rasmlar",note:"Mahalliy tayyorlik tekşiruvi. Surat yuklamaydi va AI işga tuşirmaydi. Sozlamalar operator tayyorlagan obrazga mos bölişi kerak.",book:"Kitob",style:"Uslub",hero:"Qahramon roli",choose:"Kitobni tanlang",storybook:"Ertak uslubi",watercolor:"Akvarel",pencil:"Qalam",explorer:"Sayyoh",astronaut:"Kosmonavt",check:"Tayyorlikni tekşiriş",loading:"Tekşirilmoqda…",error:"Ma’lumot yöq. Ruxsatlar, surat muddati va mahalliy sozlamalarni tekşiring.",ready:"Tayyor",not_requested:"Söralmagan",pending_review:"Tekşiruv kutilmoqda",needs_review:"Tekşiruv kerak",snapshot:"Tekşiruv vaqtidagi holat",page:"Sahifa"},
 en:{title:"Personal illustrations",note:"Local readiness check. No photo upload or AI generation. Match the design prepared by the operator.",book:"Book",style:"Style",hero:"Hero role",choose:"Select a book",storybook:"Storybook",watercolor:"Watercolor",pencil:"Pencil",explorer:"Explorer",astronaut:"Astronaut",check:"Check readiness",loading:"Checking…",error:"No available data. Check permissions, photo expiry and local settings.",ready:"Ready",not_requested:"Not requested",pending_review:"Pending review",needs_review:"Needs review",snapshot:"Status at check time",page:"Page"}
} as const;
export default function PersonalBookStatus({api,session,lang,books}:{api:string;session:string;lang:"ru"|"uz"|"en";books:readonly {id:string;title:string;pages:readonly unknown[]}[]}){
 const t=copy[lang],eligible=books.filter(b=>[8,12,20].includes(b.pages.length));
 const [book,setBook]=useState(""),[style,setStyle]=useState("storybook"),[hero,setHero]=useState("storybook");
 const [result,setResult]=useState<BookReadiness|null>(null),[error,setError]=useState(false),[busy,setBusy]=useState(false);
 const request=useRef<AbortController|null>(null);
 function clear(){request.current?.abort();request.current=null;setResult(null);setError(false);setBusy(false);}
 const selectedBook=eligible.find(b=>b.id===book);
 const selected=!!selectedBook;
 const selectedPageCount=selectedBook?.pages.length;
 useEffect(()=>{clear();return ()=>{request.current?.abort();request.current=null;};},[api,session,book,selectedPageCount]);
 async function check(){
  if(!selected||request.current)return;
  setResult(null);setError(false);setBusy(true);
  const c=new AbortController();request.current=c;
  const timer=window.setTimeout(()=>{
   if(request.current===c){c.abort();request.current=null;setBusy(false);setError(true);}
  },20000);
  try{
   const url=new URL(api);
   if(!["localhost","127.0.0.1","[::1]"].includes(url.hostname)||url.username||url.password||url.pathname!=="/"||url.search||url.hash||!["http:","https:"].includes(url.protocol)||api.replace(/\/$/,"")!==url.origin)throw Error("Local API required");
   const query=new URLSearchParams({style,hero_mode:hero});
   const r=await fetch(api.replace(/\/$/,"")+"/api/photos/books/"+encodeURIComponent(book)+"/readiness?"+query,{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",credentials:"omit",signal:c.signal});
   if(!r.ok)throw Error("Unavailable");
   const v=parseBookReadiness(await r.json());
   if(v.total_pages!==selectedPageCount)throw Error("Book page count changed");
   if(!c.signal.aborted)setResult(v);
  }catch{if(!c.signal.aborted)setError(true);}
  finally{window.clearTimeout(timer);if(request.current===c){request.current=null;setBusy(false);}}
 }
 return <section className="personal-book-status">
  <h3>{t.title}</h3><p>{t.note}</p>
  <label>{t.book}<select value={book} onChange={e=>{clear();setBook(e.target.value);}}><option value="">{t.choose}</option>{eligible.map(b=><option key={b.id} value={b.id}>{b.title}</option>)}</select></label>
  <div className="personal-book-options">
   <label>{t.style}<select value={style} onChange={e=>{clear();setStyle(e.target.value);}}>{(["storybook","watercolor","pencil"] as const).map(s=><option key={s} value={s}>{t[s]}</option>)}</select></label>
   <label>{t.hero}<select value={hero} onChange={e=>{clear();setHero(e.target.value);}}>{(["storybook","explorer","astronaut"] as const).map(s=><option key={s} value={s}>{t[s]}</option>)}</select></label>
  </div>
  <button type="button" className="secondary-button" disabled={!selected||busy} onClick={()=>void check()}>{busy?t.loading:t.check}</button>
  {error&&<p role="alert">{t.error}</p>}
  {selected&&result&&<><p role="status">{t.snapshot}: {t.ready} {result.counts.ready}/{result.total_pages}</p><progress value={result.counts.ready} max={result.total_pages} aria-label={t.ready}/><div className="personal-book-pages">{result.pages.map(p=><div key={p.page_number}><strong>{t.page} {p.page_number}</strong><small>{t[p.status]}</small></div>)}</div></>}
 </section>;
}
