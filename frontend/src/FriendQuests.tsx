import {useVisibleRefresh} from "./visible_refresh";
import {shareInvitation,nativeFeedback} from "./telegram_native";
import {useEffect,useRef,useState} from "react";
import {ArrowRight,Star,Gift,Send,Trash2,ChevronDown,Trophy} from "lucide-react";
import type {Lang} from "./i18n";
import {telegramAssertion} from "./telegram_account";
import {questCode,launchQuestCode,shareLink,parseQuest,parseResult,parseInvites,parseCatalog,type CatalogId,type CatalogItem,type Quest,type QuestResult,type Invitation} from "./friend_quest_contract";
import "./friend-quests.css";
import QuestNotificationSettings from "./QuestNotificationSettings";

const copy={
 ru:{title:"Сказочные квесты",subtitle:"10 вопросов и волшебный сундук",story:"Три поросёнка",login:"Войти для участия",create:"Создать квест",share:"Отправить другу",mine:"Мои квесты",answers:"Результаты",remove:"Удалить квест",removeConfirm:"Удалить приглашение и все его результаты?",consent:"Я родитель или законный представитель. Приглашение содержит только общедоступные вопросы.",join:"Я согласен участвовать и передать создателю квеста мой результат без имени.",shareAnswers:"Также показать выбранные мной ответы",start:"Начать квест",next:"Далее",finish:"Завершить",retry:"Играть снова",perfect:"Сундук открыт!",done:"Квест завершён!",remaining:"Осталось попыток",attempts:"Попыток",loading:"Загрузка…",error:"Не удалось выполнить запрос. Попробуйте снова.",unavailable:"Квест недоступен или истёк.",close:"Закрыть",expired:"Действует до",noResults:"Пока никто не прошёл квест.",hidden:"Ответы не раскрыты",question:"Вопрос",newQuest:"Создать свой квест"},
 uz:{title:"Sehrli kvestlar",subtitle:"10 savol va sehrli sandiq",story:"Uç çöçqa",login:"Qatnaşiş uçun kiring",create:"Kvest yaratiş",share:"Döstga yuboriş",mine:"Kvestlarim",answers:"Natijalar",remove:"Kvestni öçiriş",removeConfirm:"Taklif va uning natijalari öçirilsinmi?",consent:"Men ota-ona yoki qonuniy vakilman. Taklifda faqat ommaviy savollar bor.",join:"Qatnaşişga va natijamni kvest egasiga ismsiz yuborişga roziman.",shareAnswers:"Tanlagan javoblarimni ham körsatiş",start:"Kvestni boşlaş",next:"Keyingi",finish:"Yakunlaş",retry:"Qayta öynaş",perfect:"Sandiq oçildi!",done:"Kvest yakunlandi!",remaining:"Qolgan urinişlar",attempts:"Urinişlar",loading:"Yuklanmoqda…",error:"Sörov bajarilmadi. Qayta urinib köring.",unavailable:"Kvest mavjud emas yoki muddati tugagan.",close:"Yopiş",expired:"Amal qiliş muddati",noResults:"Hali natijalar yöq.",hidden:"Javoblar körsatilmagan",question:"Savol",newQuest:"Öz kvestingizni yarating"},
 en:{title:"Fairy tale quests",subtitle:"10 questions and a magical treasure chest",story:"The Three Little Pigs",login:"Sign in to participate",create:"Create quest",share:"Send to a friend",mine:"My quests",answers:"Results",remove:"Delete quest",removeConfirm:"Delete the invitation and all its results?",consent:"I am a parent or legal guardian. The invitation contains only public questions.",join:"I agree to participate and share my score anonymously with the quest creator.",shareAnswers:"Also share my selected answers",start:"Start quest",next:"Next",finish:"Finish",retry:"Play again",perfect:"Treasure unlocked!",done:"Quest complete!",remaining:"Attempts left",attempts:"Attempts",loading:"Loading…",error:"Unable to complete the request. Try again.",unavailable:"Quest is unavailable or expired.",close:"Close",expired:"Expires",noResults:"No completed attempts yet.",hidden:"Answers not shared",question:"Question",newQuest:"Create your own quest"}
} as const;
type Attempt={score:number;total:number;selected_options:number[]|null};
type Props={api:string;session:string|null;lang:Lang;onAccount:()=>void;embedded?:boolean;visible?:boolean};
function currentLaunch(){
 const signed=telegramAssertion();
 if(signed)return launchQuestCode(signed);
 // Only a navigation hint while SDK is loading; never an identity claim.
 const raw=new URLSearchParams(location.hash.slice(1)).get("tgWebAppData");
 return raw?launchQuestCode(raw):null;
}
export default function FriendQuests({api,session,lang,onAccount,embedded=false,visible=true}:Props){
 const t=copy[lang];
 const [launch,setLaunch]=useState(currentLaunch);
 const [open,setOpen]=useState(()=>embedded||Boolean(currentLaunch()));
 const [consent,setConsent]=useState(false),[joined,setJoined]=useState(false),[shareAnswers,setShareAnswers]=useState(false);
 const [invites,setInvites]=useState<Invitation[]>([]);
 const [catalog,setCatalog]=useState<CatalogItem[]>([]);
 const [selected,setSelected]=useState<CatalogId>("three-pigs-v1");
 const selectedStory=catalog.find(item=>item.id===selected);
 const titleFor=(id:CatalogId)=>catalog.find(item=>item.id===id)?.title??id;
 const coverFor=(id:CatalogId)=>id==="kolobok-v1"?null:"/images/classics/"+id.replace(/-v1$/,"")+"/pages/page-1.png";
 const [code,setCode]=useState<string|null>(null),[quest,setQuest]=useState<Quest|null>(null);
 const [result,setResult]=useState<QuestResult|null>(null),[answers,setAnswers]=useState<number[]>([]),[choice,setChoice]=useState<number|null>(null);
 const [busy,setBusy]=useState(false),[error,setError]=useState<"error"|"unavailable"|null>(null);
 const [detail,setDetail]=useState<{code:string;attempts:Attempt[];questions:Quest["questions"]}|null>(null);
 const [available,setAvailable]=useState(!session);
 const pending=useRef<AbortController|null>(null);
 const attemptId=useRef<string|null>(null);
 const autoOpened=useRef<string|null>(null);
 useEffect(()=>{
   const ready=()=>{const next=currentLaunch();if(next){setLaunch(next);setOpen(true);}};
   ready();window.addEventListener("wondertale:telegram-ready",ready);
   return ()=>window.removeEventListener("wondertale:telegram-ready",ready);
 },[]);
 useEffect(()=>()=>{pending.current?.abort();pending.current=null;},[]);
 async function request(path:string,signal:AbortSignal,method="GET",body?:unknown){
   if(!session)throw Error("Session required");
   const res=await fetch(api+"/api/story-quests"+path,{method,cache:"no-store",signal,
    headers:{Authorization:"Bearer "+session,...(body?{"Content-Type":"application/json"}:{})},
    ...(body?{body:JSON.stringify(body)}:{})});
   if(!res.ok)throw Error(res.status===404?"unavailable":"error");
   return res.status===204?null:await res.json();
 }
 async function run(task:(signal:AbortSignal)=>Promise<void>){
   if(pending.current)return;
   const controller=new AbortController();pending.current=controller;
   const timer=setTimeout(()=>controller.abort(),12000);
   setBusy(true);setError(null);
   try{await task(controller.signal);}
   catch(e){if(pending.current===controller)setError(e instanceof Error&&e.message==="unavailable"?"unavailable":"error");}
   finally{clearTimeout(timer);if(pending.current===controller){pending.current=null;setBusy(false);}}
 }
 async function loadInvites(signal:AbortSignal){
   const rows=parseInvites(await request("/mine",signal));
   if(!signal.aborted)setInvites(rows);
 }
 async function openQuest(target:string,signal:AbortSignal){
   if(!questCode(target))throw Error("unavailable");
   const data=parseQuest(await request("/"+target+"?language="+lang,signal));
   if(!data)throw Error("error");
   if(signal.aborted)return;
   setCode(target);setQuest(data);setAnswers([]);setChoice(null);setJoined(false);setShareAnswers(false);setResult(null);setDetail(null);attemptId.current=null;
 }
 useEffect(()=>{
   if(!session||!visible)return;
   const abort=new AbortController();
   const timer=setTimeout(()=>abort.abort(),8000);
   request("/catalog?language="+lang,abort.signal).then(data=>{
     if(!abort.signal.aborted){const items=parseCatalog(data);setCatalog(items);setAvailable(items.length>0);setSelected(old=>items.some(item=>item.id===old)?old:items[0]?.id??"three-pigs-v1");}
   }).catch(()=>{if(!abort.signal.aborted)setError("error");}).finally(()=>clearTimeout(timer));
   return ()=>{clearTimeout(timer);abort.abort();};
 },[api,session,lang,visible]);
 useVisibleRefresh(visible&&available&&Boolean(session)&&open,()=>void run(async signal=>{
   await loadInvites(signal);
   if(launch&&autoOpened.current!==launch){await openQuest(launch,signal);if(!signal.aborted)autoOpened.current=launch;}
 }));
 useEffect(()=>{
   if(!visible||!available||!session||!open||!launch||autoOpened.current===launch)return;
   void run(async signal=>{await openQuest(launch,signal);if(!signal.aborted)autoOpened.current=launch;});
 },[visible,available,session,open,launch]);
 const create=()=>run(async signal=>{
   const row=await request("",signal,"POST",{catalog_id:selected,confirm_share:true});
   if(!row||row.catalog_id!==selected||!questCode(row.code)||!shareLink(row.share_url,row.code))throw Error("error");
   if(signal.aborted)return;
   setConsent(false);
   setInvites(old=>[{...row,attempt_count:0},...old.filter(i=>i.code!==row.code)].slice(0,10));
 });
 const share=(invite:Invitation)=>{
   const link=shareLink(invite.share_url,invite.code);
   if(!link)return;
   shareInvitation(link,t.title+" ✨");
 };
 const viewResults=(invite:Invitation)=>run(async signal=>{
   const [data,rawQuiz]=await Promise.all([request("/"+invite.code+"/results",signal),request("/"+invite.code+"?language="+lang,signal)]);
   const quiz=parseQuest(rawQuiz);
   if(!quiz||!Array.isArray(data?.attempts))throw Error("error");
   const rows:Attempt[]=data.attempts.filter((a:Attempt)=>Number.isInteger(a?.score)&&a.score>=0&&a.score<=10&&a.total===10&&
      (a.selected_options===null||(Array.isArray(a.selected_options)&&a.selected_options.length===10&&a.selected_options.every(v=>Number.isInteger(v)&&v>=0&&v<=2))));
   if(!signal.aborted)setDetail({code:invite.code,attempts:rows,questions:quiz.questions});
 });
 const remove=(invite:Invitation)=>{if(!window.confirm(t.removeConfirm))return;void run(async signal=>{
   await request("/"+invite.code,signal,"DELETE");
   if(!signal.aborted){setInvites(old=>old.filter(i=>i.code!==invite.code));if(detail?.code===invite.code)setDetail(null);}
 });};
 const next=()=>{
   if(!quest||!code||choice===null||busy||!joined)return;
   const picked=[...answers,choice];
   if(picked.length<10){setAnswers(picked);setChoice(null);return;}
   void run(async signal=>{
     attemptId.current??=crypto.randomUUID();
     const data=parseResult(await request("/"+code+"/attempts",signal,"POST",{
       attempt_id:attemptId.current,answers:picked,confirm_participation:true,share_answers:shareAnswers}));
     if(!data)throw Error("error");
     if(!signal.aborted){setResult(data);if(data.treasure_unlocked)nativeFeedback("success");setAnswers(picked);setChoice(null);window.dispatchEvent(new Event("wondertale:kingdom-refresh"));}
   });
 };
 if(!available)return embedded?<p role="status">{error?t[error]:t.loading}</p>:null;
 const q=quest?.questions[answers.length];
 return <section className="wt-friend-quests" aria-label={t.title}>
   <button type="button" className="wt-quest-heading" aria-expanded={open} disabled={embedded} onClick={()=>setOpen(v=>!v)}>
    <span className="wt-quest-icon"><Gift size={22}/></span><span><strong>{t.title}</strong><small>{t.subtitle}</small></span><ChevronDown size={18}/>
   </button>
   {open&&<div className="wt-quest-body">
    {!session?<button type="button" className="secondary-button" onClick={onAccount}>{t.login}<ArrowRight size={16}/></button>:<>
      {error&&<p role="alert" className="wt-quest-error">{t[error]}</p>}
      {quest&&code?<div className="wt-quest-play">
       <div className="wt-quest-top"><strong>{quest.title}</strong><button type="button" className="text-link" disabled={busy} onClick={()=>{setQuest(null);setCode(null);setResult(null);setDetail(null);}}>{t.close}</button></div>
       {result?<div className="wt-quest-result" role="status">
         {result.treasure_unlocked&&<div className="wt-quest-confetti" aria-hidden="true">{Array.from({length:18},(_,i)=><i key={i} style={{left:(i*37%100)+"%",animationDelay:(i%6)*.07+"s",background:["#f1b642","#ad79ec","#55c7ac"][i%3]}}/>)}</div>}
         <div className="wt-quest-prize">{result.treasure_unlocked?<Trophy size={42}/>:<Gift size={42}/>}</div>
         <h3>{result.treasure_unlocked?t.perfect:t.done}</h3><strong className="wt-quest-score">{result.score}/10</strong>
         <div className="wt-quest-stars" aria-hidden="true">{Array.from({length:10},(_,i)=><Star key={i} size={22} className={i<result.stars?"earned":""}/>)}</div>
         <small>{t.remaining}: {result.attempts_remaining}</small>
         {result.attempts_remaining>0&&<button type="button" className="secondary-button" onClick={()=>void run(signal=>openQuest(code,signal))}>{t.retry}</button>}
         <button type="button" className="primary-button" onClick={()=>{setQuest(null);setCode(null);setResult(null);}}>{t.newQuest}</button>
       </div>:quest.attempts_remaining===0?<p>{t.remaining}: 0</p>:!joined?<div className="wt-quest-controls">
         <p>{t.join}</p>
         <label><input type="checkbox" checked={shareAnswers} onChange={e=>setShareAnswers(e.target.checked)}/><span>{t.shareAnswers}</span></label>
         <button type="button" className="primary-button" onClick={()=>setJoined(true)}>{t.start}</button>
       </div>:q&&<>
         <div className="wt-quest-progress"><span>{t.question} {answers.length+1}/10</span><progress max={10} value={answers.length}/></div>
         <h3>{q.text}</h3>
         <div className="wt-quest-options">{q.options.map((option,i)=><button key={i} type="button" aria-pressed={choice===i} disabled={busy||attemptId.current!==null} onClick={()=>setChoice(i)}><span>{String.fromCharCode(65+i)}</span>{option}</button>)}</div>
         <button type="button" className="primary-button" disabled={choice===null||busy} onClick={next}>{answers.length===9?t.finish:t.next}</button>
       </>}
      </div>:<>
       <div className="wt-quest-catalog">{catalog.map(item=><button key={item.id} type="button" disabled={busy} aria-pressed={selected===item.id} onClick={()=>{setSelected(item.id);setConsent(false);}}>{coverFor(item.id)?<img src={coverFor(item.id)??undefined} alt="" loading="lazy" width={48} height={48}/>:<span aria-hidden="true">🍞</span>}<strong>{item.title}</strong><small>{item.question_count}</small></button>)}</div>
       <div className="wt-quest-controls"><label><input type="checkbox" checked={consent} disabled={busy} onChange={e=>setConsent(e.target.checked)}/><span>{t.consent}</span></label>
       <button type="button" className="primary-button" disabled={!consent||busy||!selectedStory} onClick={()=>void create()}>{t.create}</button></div>
      </>}
      {!quest&&<QuestNotificationSettings api={api} session={session} lang={lang}/>}
      {!quest&&invites.length>0&&<div className="wt-quest-invites"><h3>{t.mine}</h3>{invites.map(invite=><article key={invite.code}>
       <strong>{titleFor(invite.catalog_id)}</strong><small>{t.attempts}: {invite.attempt_count} · {t.expired}: {new Date(invite.expires_at*1000).toLocaleDateString(lang==="uz"?"uz-Latn":lang)}</small>
       <button type="button" className="primary-button" disabled={busy} onClick={()=>share(invite)}><Send size={16}/>{t.share}</button>
       <div className="wt-quest-actions"><button type="button" className="secondary-button" disabled={busy} onClick={()=>void viewResults(invite)}>{t.answers}</button><button type="button" className="secondary-button" disabled={busy} onClick={()=>remove(invite)}><Trash2 size={16}/>{t.remove}</button></div>
      </article>)}</div>}
      {!quest&&detail&&<div className="wt-quest-details"><div className="wt-quest-top"><strong>{t.answers}</strong><button type="button" className="text-link" onClick={()=>setDetail(null)}>{t.close}</button></div>
       {detail.attempts.length===0?<p>{t.noResults}</p>:detail.attempts.map((a,i)=><details key={i}><summary>{t.attempts} {i+1}: {a.score}/10</summary>{a.selected_options?<ol>{a.selected_options.map((option,j)=><li key={j}>{detail.questions[j].text}: <strong>{detail.questions[j].options[option]}</strong></li>)}</ol>:<p>{t.hidden}</p>}</details>)}
      </div>}
      {busy&&<p role="status">{t.loading}</p>}
    </>}
   </div>}
 </section>;
}
