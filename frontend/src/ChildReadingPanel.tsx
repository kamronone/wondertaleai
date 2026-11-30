import {useEffect,useRef,useState} from "react";
import type {Lang} from "./i18n";
import {BookOpen,ChevronDown} from "lucide-react";
import {parseChildProgress,readingSelection,type ChildProgress} from "./child_reading_progress";
const copy={
 ru:{title:"Чтение каждого ребёнка",note:"Родитель вручную отмечает страницу. Это не автоматический учёт времени или подтверждение чтения.",child:"Ребёнок",book:"Книга",choose:"Выберите",page:"Страница",save:"Сохранить",remove:"Удалить отметку",refresh:"Обновить",loading:"Загрузка…",error:"Не удалось подтвердить данные. Обновите список перед повтором.",empty:"Сначала создайте детский профиль.",records:"Книг с отметками",final:"Дошли до конца",noRecords:"Отметок пока нет."},
 uz:{title:"Har bir bolaning oqişi",note:"Ota-ona sahifani qölda belgilaydi. Bu avtomatik vaqt hisobi yoki oqiş tasdiği emas.",child:"Bola",book:"Kitob",choose:"Tanlang",page:"Sahifa",save:"Saqlash",remove:"Belgini öçiriş",refresh:"Yangilaş",loading:"Yuklanmoqda…",error:"Ma’lumot tasdiqlanmadi. Qayta urinişdan oldin röyxatni yangilang.",empty:"Avval bola profilini yarating.",records:"Belgili kitoblar",final:"Oxirgi sahifaga yetildi",noRecords:"Hali belgilar yöq."},
 en:{title:"Each child's reading",note:"A parent records the page manually. This is not automatic time tracking or proof of reading.",child:"Child",book:"Book",choose:"Select",page:"Page",save:"Save",remove:"Remove entry",refresh:"Refresh",loading:"Loading…",error:"Could not confirm data. Refresh before retrying.",empty:"Create a child profile first.",records:"Books with entries",final:"Final page reached",noRecords:"No entries yet."}
} as const;
export default function ChildReadingPanel({api,session,lang,books}:{api:string;session:string;lang:Lang;books:readonly {id:string;title:string;pages:readonly unknown[]}[]}){
 const t=copy[lang],base=api.replace(/\/$/,"")+"/api/children";
 const [rows,setRows]=useState<ChildProgress[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(false);
 const [child,setChild]=useState(""),[book,setBook]=useState(""),[page,setPage]=useState(1);
 const active=useRef<AbortController|null>(null);
 const chosen=rows.find(r=>r.id===child),chosenBook=books.find(b=>b.id===book&&b.pages.length>=1&&b.pages.length<=30);
 const entry=chosen?.books.find(b=>b.book_id===book);
 async function run(method:"GET"|"PUT"|"DELETE"="GET"){
  if(active.current)return;
  if(method!=="GET"&&(!chosen||error))return;
  if(method==="PUT"&&(!chosenBook||!Number.isInteger(page)||page<1||page>chosenBook.pages.length))return;
  if(method==="DELETE"&&!entry)return;
  const controller=new AbortController();active.current=controller;setBusy(true);setError(false);
  const headers={Authorization:"Bearer "+session,"Content-Type":"application/json"};
  const options={headers,cache:"no-store" as const,redirect:"error" as const,credentials:"omit" as const,signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])};
  try{
   if(method!=="GET"){
    const r=await fetch(base+"/"+encodeURIComponent(child)+"/reading-progress/"+encodeURIComponent(book),{...options,method,...(method==="PUT"?{body:JSON.stringify({page})}:{})});
    if(!r.ok)throw Error("Unavailable");
   }
   const r=await fetch(base+"/reading-progress",options);
   if(!r.ok)throw Error("Unavailable");
   const result=parseChildProgress(await r.json());
   if(active.current===controller){
    const selection=readingSelection(result,books,child,book);
    setRows(result);setChild(selection.child);setBook(selection.book);setPage(selection.page);
   }
  }catch{if(active.current===controller){setRows([]);setError(true);}}
  finally{if(active.current===controller){active.current=null;setBusy(false);}}
 }
 useEffect(()=>{setRows([]);setChild("");setBook("");setPage(1);void run();return()=>{active.current?.abort();active.current=null;};},[api,session]);
 function selectBook(id:string,selected=chosen){
  const selection=readingSelection(rows,books,selected?.id??"",id);
  setBook(selection.book);setPage(selection.page);
 }
 return <details className="parent-dashboard" onToggle={e=>{if(e.currentTarget.open&&!busy)void run();}}>
 <summary><span className="parent-dashboard-icon"><BookOpen size={19} aria-hidden="true"/></span><span className="parent-dashboard-title"><strong>{t.title}</strong></span><ChevronDown size={18} aria-hidden="true" className="parent-dashboard-chevron"/></summary>
 <div className="parent-dashboard-content child-reading-panel" aria-busy={busy}>
 <p className="parent-dashboard-note">{t.note}</p>
 <button type="button" className="parent-account-secondary" disabled={busy} onClick={()=>void run()}>{t.refresh}</button>
 {busy&&<p role="status">{t.loading}</p>}{error&&<p role="alert">{t.error}</p>}
 {!busy&&!error&&!rows.length&&<p>{t.empty}</p>}
 {rows.map(r=><div key={r.id} className="child-reading-summary"><strong>{r.nickname}</strong><small>{t.records}: {r.books.length} · {t.final}: {r.books.filter(b=>b.page===b.page_count).length}</small></div>)}
 {rows.length>0&&<>
 <label>{t.child}<select disabled={busy} value={chosen?child:""} onChange={e=>{setChild(e.target.value);selectBook("",rows.find(r=>r.id===e.target.value));}}><option value="">{t.choose}</option>{rows.map(r=><option key={r.id} value={r.id}>{r.nickname}</option>)}</select></label>
 {chosen&&<><label>{t.book}<select disabled={busy} value={chosenBook?book:""} onChange={e=>selectBook(e.target.value)}><option value="">{t.choose}</option>{books.filter(b=>b.pages.length>=1&&b.pages.length<=30).map(b=><option key={b.id} value={b.id}>{b.title}</option>)}</select></label>
 {chosenBook&&<><label>{t.page}<select disabled={busy} value={page} onChange={e=>setPage(Number(e.target.value))}>{Array.from({length:chosenBook.pages.length},(_,i)=><option key={i+1} value={i+1}>{i+1}</option>)}</select></label><button type="button" className="parent-account-primary" disabled={busy||error||page<1||page>chosenBook.pages.length} onClick={()=>void run("PUT")}>{t.save}</button>{entry&&<button type="button" className="parent-account-secondary" disabled={busy||error} onClick={()=>void run("DELETE")}>{t.remove}</button>}</>}
 {!chosen.books.length?<p>{t.noRecords}</p>:chosen.books.map(r=><div key={r.book_id} className="child-reading-summary"><small>{books.find(b=>b.id===r.book_id)?.title??t.book}: {r.page}/{r.page_count}</small><progress className="child-reading-position" value={r.page} max={r.page_count} aria-label={t.page+": "+r.page+"/"+r.page_count}/></div>)}
 </>}</>}
 </div></details>;
}
