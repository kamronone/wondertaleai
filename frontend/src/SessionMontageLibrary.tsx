import {useEffect,useState} from "react";
import type {Lang} from "./i18n";
import {MAX_MONTAGE_BYTES} from "./montage_recording_buffer";

export type SessionMontage={id:string;title:string;blob:Blob};
export const MAX_SESSION_FILMS=3;
/** No persistent storage: recorded voices stay in memory during the studio session. */
export function addSessionMontage(films:readonly SessionMontage[],item:SessionMontage):readonly SessionMontage[]{
 if(films.length>=MAX_SESSION_FILMS||films.some(film=>film.id===item.id||film.blob===item.blob)||
    !item.blob.size||!/^video\/(mp4|webm)(?:;|$)/i.test(item.blob.type)||
    films.reduce((sum,film)=>sum+film.blob.size,item.blob.size)>MAX_MONTAGE_BYTES)return films;
 return [...films,item];
}
/** Display only local metadata; never put story titles in downloaded filenames. */
export function montageFileInfo(blob:Blob,locale:string):string{
 const format=blob.type.toLowerCase().startsWith("video/mp4")?"MP4":"WebM";
 const mib=blob.size/(1024*1024);
 return format+" · "+new Intl.NumberFormat(locale,{maximumFractionDigits:1,minimumFractionDigits:1}).format(mib)+" MiB";
}
export const montageLibraryCopy={
 ru:{title:"Мои мультфильмы",note:"Только до выхода из студии. Скачайте видео, чтобы сохранить его надолго.",add:"Добавить в мои мультфильмы",added:"Добавлено",limit:"Лимит библиотеки. Скачайте или удалите один из роликов.",watch:"Смотреть",remove:"Удалить",download:"Скачать",close:"Закрыть"},
 uz:{title:"Multfilmlarim",note:"Faqat studiyadan çiqqunça. Videoni saqlaş uçun yuklab oling.",add:"Multfilmlarimga qöşiş",added:"Qöşildi",limit:"Kutubxona limiti. Videoni yuklab oling yoki bittasini öçiring.",watch:"Tomoşa qiliş",remove:"Öçiriş",download:"Yuklaş",close:"Yopiş"},
 en:{title:"My cartoons",note:"Available until you leave the studio. Download a video to keep it.",add:"Add to my cartoons",added:"Added",limit:"Library limit. Download or remove a video.",watch:"Watch",remove:"Delete",download:"Download",close:"Close"}
} as const;

function MontagePlayer({film,lang}:{film:SessionMontage;lang:Lang}){
 const [url,setUrl]=useState("");
 const [duration,setDuration]=useState<number|null>(null);
 useEffect(()=>{
  const objectUrl=URL.createObjectURL(film.blob);
  setUrl(objectUrl);setDuration(null);
  return ()=>URL.revokeObjectURL(objectUrl);
 },[film.blob]);
 return url?<div className="cartoon-export-result">
  <video src={url} aria-label={film.title} controls playsInline preload="metadata" onLoadedMetadata={event=>{const seconds=event.currentTarget.duration;setDuration(Number.isFinite(seconds)&&seconds>0?Math.round(seconds):null);}}/>
  <p className="cartoon-notice wt-montage-meta">{montageFileInfo(film.blob,lang)}{duration!==null&&" · "+Math.floor(duration/60)+":"+String(duration%60).padStart(2,"0")}</p>
  <a className="secondary-button cartoon-offline-button cartoon-export-action" href={url}
   download={"ertakcha-story."+(film.blob.type.toLowerCase().startsWith("video/mp4")?"mp4":"webm")}>{montageLibraryCopy[lang].download}</a>
 </div>:null;
}

export default function SessionMontageLibrary({films,lang,onRemove,onPlay}:{films:readonly SessionMontage[];lang:Lang;onRemove:(id:string)=>void;onPlay:()=>void}){
 const t=montageLibraryCopy[lang];
 const [selected,setSelected]=useState<string|null>(null);
 const film=films.find(item=>item.id===selected);
 useEffect(()=>{
  const hide=()=>{if(document.hidden)setSelected(null);};
  document.addEventListener("visibilitychange",hide);
  return ()=>document.removeEventListener("visibilitychange",hide);
 },[]);
 return <section className="form-card cartoon-player cartoon-session-library" aria-label={t.title}>
  <div className="cartoon-export-heading"><h2>{t.title}</h2><span className="cartoon-export-time">{films.length}/{MAX_SESSION_FILMS}</span></div>
  <p className="cartoon-notice">{t.note}</p>
  {film&&<><MontagePlayer key={film.id} film={film} lang={lang}/><button type="button" className="secondary-button cartoon-offline-button cartoon-export-action" onClick={()=>setSelected(null)}>{t.close}</button></>}
  {films.map(item=><div className="cartoon-session-row" key={item.id}>
   <div className="wt-montage-info"><strong>{item.title}</strong><span className="cartoon-notice wt-montage-meta">{montageFileInfo(item.blob,lang)}</span></div>
   <button type="button" className="secondary-button cartoon-offline-button" onClick={()=>{if(selected===item.id){setSelected(null);return;}onPlay();setSelected(item.id);}}>{selected===item.id?t.close:t.watch}</button>
   <button type="button" className="secondary-button cartoon-offline-button" onClick={()=>{if(selected===item.id)setSelected(null);onRemove(item.id);}}>{t.remove}</button>
  </div>)}
 </section>;
}
