import {useEffect,useRef,useState} from "react";
const MAX_BYTES=16*1024*1024;
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
type Film={id:string;book_id:string;duration_seconds:number;byte_count:number;expires_at:number};
export function parseLocalFilms(raw:unknown):Film[]{
 if(!Array.isArray(raw)||raw.length>20)throw Error("Invalid films");
 const seen=new Set<string>();
 return raw.map(value=>{
  if(!value||typeof value!=="object")throw Error("Invalid film");
  const r=value as Record<string,unknown>;
  if(typeof r.id!=="string"||!uuid.test(r.id)||seen.has(r.id)||typeof r.book_id!=="string"||!uuid.test(r.book_id)||r.synthetic!==true||typeof r.duration_seconds!=="number"||![32,48,64,72,80,96,120,160].includes(r.duration_seconds)||typeof r.byte_count!=="number"||!Number.isSafeInteger(r.byte_count)||r.byte_count<12||r.byte_count>MAX_BYTES||typeof r.expires_at!=="number"||!Number.isSafeInteger(r.expires_at)||r.expires_at<=0)throw Error("Invalid film");
  seen.add(r.id);
  return {id:r.id,book_id:r.book_id,duration_seconds:r.duration_seconds,byte_count:r.byte_count,expires_at:r.expires_at};
 });
}
const labels={
 ru:{title:"Мои тестовые мультфильмы",note:"Локальные ролики без звука. Доступ ограничен сроком хранения.",refresh:"Обновить",watch:"Смотреть",close:"Закрыть",empty:"Готовых роликов пока нет.",error:"Видео недоступно. Обновите список.",loading:"Загрузка…",film:"Мультфильм",seconds:"сек."},
 uz:{title:"Sinov multfilmlarim",note:"Mahalliy ovozsiz videolar. Saqlaş muddati çeklangan.",refresh:"Yangilaş",watch:"Tomoşa qiliş",close:"Yopiş",empty:"Tayyor videolar yöq.",error:"Video mavjud emas. Röyxatni yangilang.",loading:"Yuklanmoqda…",film:"Multfilm",seconds:"son."},
 en:{title:"My test cartoons",note:"Local silent videos with limited retention.",refresh:"Refresh",watch:"Watch",close:"Close",empty:"No completed videos yet.",error:"Video unavailable. Refresh the list.",loading:"Loading…",film:"Cartoon",seconds:"sec."}
} as const;
export default function CartoonFilmLibrary({api,session,lang,books}:{api:string;session:string;lang:"ru"|"uz"|"en";books:readonly {id:string;title:string}[]}){
 const t=labels[lang],base=api.replace(/\/$/,"")+"/api/books/cartoon-films";
 const [rows,setRows]=useState<Film[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(false),[playing,setPlaying]=useState<{url:string;expires:number}|null>(null);
 const current=useRef<AbortController|null>(null),objectUrl=useRef<string|null>(null);
 function clear(){
  current.current?.abort();current.current=null;
  if(objectUrl.current){URL.revokeObjectURL(objectUrl.current);objectUrl.current=null;}
 }
 function close(){clear();setPlaying(null);setBusy(false);}
 async function request(film?:Film){
  close();setBusy(true);setError(false);
  const c=new AbortController();current.current=c;
  try{
   const url=new URL(api);
   if(!["localhost","127.0.0.1","[::1]"].includes(url.hostname)||url.username||url.password||url.pathname!=="/"||url.search||url.hash||!["http:","https:"].includes(url.protocol)||api.replace(/\/$/,"")!==url.origin)throw Error("Local only");
   const r=await fetch(base+(film?"/"+encodeURIComponent(film.id):""),{headers:{Authorization:"Bearer "+session},cache:"no-store",redirect:"error",credentials:"omit",signal:AbortSignal.any([c.signal,AbortSignal.timeout(30000)])});
   if(!r.ok)throw Error("Unavailable");
   if(film){
    if(r.headers.get("content-type")?.split(";")[0]!=="video/mp4"||film.expires_at<=Date.now()/1000||!r.body)throw Error("Invalid video");
    const reader=r.body.getReader(),chunks:Uint8Array<ArrayBuffer>[]=[];
    let total=0,complete=false;
    try{
     while(true){
      if(c.signal.aborted)throw new DOMException("Aborted","AbortError");
      const {value,done}=await reader.read();
      if(c.signal.aborted)throw new DOMException("Aborted","AbortError");
      if(done){complete=true;break;}
      total+=value.byteLength;
      if(total>MAX_BYTES||total>film.byte_count){await reader.cancel();throw Error("Video too large");}
      chunks.push(new Uint8Array(value));
     }
    }finally{if(!complete)void reader.cancel().catch(()=>{});reader.releaseLock();}
    if(total!==film.byte_count||film.expires_at<=Date.now()/1000)throw Error("Invalid video");
    if(current.current!==c||document.hidden)return;
    const blob=new Blob(chunks,{type:"video/mp4"});
    const header=new Uint8Array(await blob.slice(0,12).arrayBuffer());
    if(header[4]!==102||header[5]!==116||header[6]!==121||header[7]!==112)throw Error("Invalid MP4 signature");
    if(current.current!==c||document.hidden||film.expires_at<=Date.now()/1000)return;
    const src=URL.createObjectURL(blob);
    objectUrl.current=src;setPlaying({url:src,expires:film.expires_at});
   }else{
    const result=parseLocalFilms(await r.json());
    if(current.current===c)setRows(result.filter(f=>f.expires_at>Date.now()/1000));
   }
  }catch{if(current.current===c)setError(true);}
  finally{if(current.current===c){current.current=null;setBusy(false);}}
 }
 useEffect(()=>{
  setRows([]);setPlaying(null);void request();
  const hide=()=>{if(document.hidden)close();};
  document.addEventListener("visibilitychange",hide);
  return ()=>{clear();document.removeEventListener("visibilitychange",hide);};
 },[api,session]);
 useEffect(()=>{
  if(!playing)return;
  const timer=window.setTimeout(close,Math.max(0,playing.expires*1000-Date.now()));
  return ()=>window.clearTimeout(timer);
 },[playing]);
 return <section className="personal-book-status" aria-busy={busy}>
 <h3>{t.title}</h3><p>{t.note}</p><button type="button" className="secondary-button" disabled={busy} onClick={()=>void request()}>{t.refresh}</button>
 {busy&&<p role="status">{t.loading}</p>}{error&&<p role="alert">{t.error}</p>}{!busy&&!error&&!rows.length&&<p>{t.empty}</p>}
 {playing&&<><video src={playing.url} controls playsInline preload="metadata" controlsList="nodownload" style={{width:"100%",maxHeight:320,borderRadius:12}}/><button type="button" className="secondary-button" onClick={close}>{t.close}</button></>}
 <div className="personal-book-pages">{rows.map(f=><div key={f.id}><strong>{books.find(b=>b.id===f.book_id)?.title??t.film}</strong><small>{f.duration_seconds} {t.seconds}</small><button type="button" className="secondary-button" disabled={busy} onClick={()=>void request(f)}>{t.watch}</button></div>)}</div>
 </section>;
}
