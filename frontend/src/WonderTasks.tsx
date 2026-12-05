import {useVisibleRefresh} from "./visible_refresh";
import {nativeFeedback} from "./telegram_native";
import {useEffect,useRef,useState} from "react";
import {BookOpen,ChevronDown,Medal,CheckCircle2} from "lucide-react";
import type {Lang} from "./i18n";
import {parseTask,parseTaskResult,type Task} from "./wondertasks_contract";
import "./wondertasks.css";
const copy={
 ru:{title:"Сказочное задание дня",subtitle:"Три вопроса и памятный значок",start:"Начать",next:"Далее",finish:"Завершить",again:"Попробовать снова",done:"Задание выполнено!",result:"Результат",remaining:"Осталось попыток",badges:"Значки сказок",note:"Играй, когда хочется. Пропуск дня не отменяет награды.",error:"Не удалось сохранить результат. Проверьте интернет.",refresh:"Задание обновилось. Откройте новое.",question:"Вопрос",pass:"Два правильных ответа из трёх открывают значок."},
 uz:{title:"Kunning ertak vazifasi",subtitle:"Uç savol va esdalik nişoni",start:"Boşlaş",next:"Keyingi",finish:"Yakunlaş",again:"Qayta uriniş",done:"Vazifa bajarildi!",result:"Natija",remaining:"Qolgan urinişlar",badges:"Ertak nişonlari",note:"Istagan payt öynang. Bir kunni ötkazib yuboriş mukofotlarni yöq qilmaydi.",error:"Natijani saqlab bölmadi. Internetni tekşiring.",refresh:"Vazifa yangilandi. Yangi vazifani oçing.",question:"Savol",pass:"Uçta savoldan ikkita toğri javob nişonni oçadi."},
 en:{title:"Story task of the day",subtitle:"Three questions and a keepsake badge",start:"Start",next:"Next",finish:"Finish",again:"Try again",done:"Task complete!",result:"Result",remaining:"Attempts left",badges:"Story badges",note:"Play whenever you like. Missing a day never removes rewards.",error:"Unable to save the result. Check your connection.",refresh:"The task changed. Open the new one.",question:"Question",pass:"Two correct answers out of three unlock a badge."}
} as const;
export default function WonderTasks({api,session,lang,embedded=false,visible=true}:{api:string;session:string;lang:Lang;embedded?:boolean;visible?:boolean}){
 const t=copy[lang];
 const [data,setData]=useState<Task|null>(null),[open,setOpen]=useState(embedded),[started,setStarted]=useState(false);
 const [answers,setAnswers]=useState<number[]>([]),[choice,setChoice]=useState<number|null>(null),[score,setScore]=useState<number|null>(null);
 const [busy,setBusy]=useState(false),[error,setError]=useState<"error"|"refresh"|null>(null);
 const active=useRef<AbortController|null>(null),attemptId=useRef<string|null>(null);
 function reset(){setStarted(false);setAnswers([]);setChoice(null);setScore(null);attemptId.current=null;}
 async function request(submit=false,picks:number[]=[]){
  if(active.current)return;
  const c=new AbortController();active.current=c;const timer=setTimeout(()=>c.abort(),12000);
  setBusy(true);setError(null);
  try{
   if(submit&&(!data||picks.length!==3))throw Error("Missing task");
   if(submit&&!attemptId.current)attemptId.current=crypto.randomUUID();
   const res=await fetch(api+"/api/wondertasks"+(submit?"/attempts":"?language="+lang),{method:submit?"POST":"GET",signal:c.signal,cache:"no-store",
     headers:{Authorization:"Bearer "+session,...(submit?{"Content-Type":"application/json"}:{})},
     ...(submit?{body:JSON.stringify({day:data?.day,attempt_id:attemptId.current,answers:picks,language:lang})}:{})});
   if(res.status===409&&submit){reset();setError("refresh");return;}
   if(!res.ok)throw Error("Rejected");
   const raw=await res.json();if(c.signal.aborted||active.current!==c)return;
   if(submit){
    const result=parseTaskResult(raw);if(!result)throw Error("Invalid result");
    setData(result.task);setScore(result.score);if(result.score>=2)nativeFeedback("success");setStarted(false);setChoice(null);setAnswers([]);attemptId.current=null;
   }else{
    const next=parseTask(raw);if(!next)throw Error("Invalid task");
    if(data&&next.day!==data.day)reset();setData(next);
   }
  }catch{if(active.current===c)setError("error");}
  finally{clearTimeout(timer);if(active.current===c){active.current=null;setBusy(false);}}
 }
 useEffect(()=>()=>{active.current?.abort();active.current=null;},[api,session,lang]);
 useVisibleRefresh(visible&&!started,()=>void request(),[],lang);
 const next=()=>{
  if(choice===null||busy||!data||!started)return;
  const picks=[...answers,choice];
  if(picks.length<3){setAnswers(picks);setChoice(null);return;}
  void request(true,picks);
 };
 if(!data)return embedded?<p role="status">{error?t[error]:(({ru:"Загрузка…",uz:"Yuklanmoqda…",en:"Loading…"} as const)[lang])}</p>:null;
 const q=data.questions[answers.length];
 const count=data.badges.filter(b=>b.earned).length;
 return <section className="wt-tasks" aria-label={t.title}>
  <button type="button" className="wt-tasks-heading" aria-expanded={open} disabled={embedded} onClick={()=>{setOpen(v=>!v);if(!open&&!started&&visible)void request();}}>
    <span className="wt-tasks-icon"><BookOpen size={21}/></span><span><strong>{t.title}</strong><small>{t.subtitle}</small></span>{data.completed&&<CheckCircle2 size={18}/>}<ChevronDown size={17}/>
  </button>
  {open&&<div className="wt-tasks-body">
    <strong>{data.title}</strong><p>{t.pass}</p>
    {score!==null&&<div className="wt-task-result" role="status"><Medal size={28}/><strong>{score>=2?t.done:t.result}: {score}/3</strong></div>}
    {started&&q?<><small>{t.question} {answers.length+1}/3</small><progress max={3} value={answers.length}/><strong>{q.text}</strong>
      <div className="wt-task-options">{q.options.map((option,i)=><button type="button" key={i} aria-pressed={choice===i} disabled={busy||attemptId.current!==null} onClick={()=>setChoice(i)}>{option}</button>)}</div>
      <button type="button" className="primary-button" disabled={choice===null||busy} onClick={next}>{answers.length===2?t.finish:t.next}</button>
    </>:data.completed?<p role="status">{t.done}</p>:data.attempts_remaining>0?<button className="primary-button" type="button" disabled={busy} onClick={()=>{reset();setStarted(true);}}>{score===null?t.start:t.again}</button>:null}
    <small>{t.remaining}: {data.attempts_remaining}</small>
    {error&&<p role="alert">{t[error]}</p>}{error==="refresh"&&<button className="secondary-button" type="button" disabled={busy} onClick={()=>void request()}>{t.start}</button>}
    <strong>{t.badges} {count}/4</strong><div className="wt-task-badges">{data.badges.map(b=><div key={b.id} data-earned={b.earned}><Medal size={23}/><small>{b.title}</small></div>)}</div>
    <p>{t.note}</p>
  </div>}
 </section>;
}
