import {useEffect,useState} from "react";
import type {GameId} from "./story_game_rewards";
import {createMemory,revealMemory,hideMemory,type PairCount} from "./story_memory";
import type {GameLang} from "./story_mini_games";
const labels={
 ru:{difficulty:"Количество пар",prompt:"Открой две одинаковые картинки.",card:"Карточка",closed:"закрыта",matched:"найдена пара",pairs:"Пары",moves:"Ходы",again:"Новая игра",hide:"Продолжить",mismatch:"Картинки разные. Запомни их!",done:"Все пары найдены!",art:["Три поросёнка","Красная Шапочка","Золушка","Рапунцель"]},
 uz:{difficulty:"Juftliklar soni",prompt:"Ikkita bir xil rasmni oç.",card:"Kartochka",closed:"yopiq",matched:"juft topildi",pairs:"Juftliklar",moves:"Yurişlar",again:"Yangi öyin",hide:"Davom etiş",mismatch:"Rasmlar har xil. Ularni eslab qol!",done:"Barça juftliklar topildi!",art:["Uç çoçqa","Qizil qalpoqça","Zoluşka","Rapunsel"]},
 en:{difficulty:"Number of pairs",prompt:"Find two matching pictures.",card:"Card",closed:"hidden",matched:"matched",pairs:"Pairs",moves:"Moves",again:"New game",hide:"Continue",mismatch:"Different pictures. Remember them!",done:"All pairs found!",art:["Three little pigs","Little Red Riding Hood","Cinderella","Rapunzel"]}
} as const;
const ids=["three-pigs","red-hood","cinderella","rapunzel"] as const;
export default function StoryMemoryGame({lang,onComplete}:{lang:GameLang;onComplete:(game:GameId)=>void}){
 const t=labels[lang];
 const [count,setCount]=useState<PairCount>(3);
 const [state,setState]=useState(()=>createMemory(3));
 const [missing,setMissing]=useState<string[]>([]);
 const done=state.matched.length===state.cards.length;
 useEffect(()=>{if(done)onComplete("memory");},[done,onComplete]);
 function restart(n:PairCount){setCount(n);setState(createMemory(n));}
 return <div className="story-memory-game">
 <label>{t.difficulty}<select value={count} onChange={e=>restart(Number(e.target.value) as PairCount)}>{[2,3,4].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
 <p>{t.prompt}</p>
 <div className="mini-game-progress"><span>{t.pairs} {state.matched.length/2}/{count}</span><progress value={state.matched.length/2} max={count} aria-label={t.pairs}/></div>
 <div className="story-memory-grid">
 {state.cards.map((card,i)=>{
  const matched=state.matched.includes(card.id),visible=matched||state.open.includes(card.id);
  const name=t.art[ids.indexOf(card.art)];
  return <button type="button" key={card.id} className={"story-memory-card"+(visible?" revealed":"")+(matched?" matched":"")} aria-label={t.card+" "+(i+1)+": "+(visible?name+(matched?", "+t.matched:""):t.closed)} disabled={matched||state.open.includes(card.id)||state.open.length===2} onClick={()=>setState(previous=>revealMemory(previous,card.id))}>
   {visible?(missing.includes(card.art)?<span className="story-memory-fallback">{name}</span>:<img src={"/images/classics/"+card.art+"/pages/page-1.png"} alt="" onError={()=>setMissing(prev=>prev.includes(card.art)?prev:[...prev,card.art])}/>):<span aria-hidden="true">?</span>}
   {matched&&<span className="story-memory-check" aria-hidden="true">✓</span>}
  </button>;
 })}
 </div>
 <p role="status">{done?"★ "+t.done:state.open.length===2?t.mismatch:t.moves+": "+state.moves}</p>
 <div className="story-memory-actions">
 {state.open.length===2&&<button type="button" onClick={()=>setState(hideMemory)}>{t.hide}</button>}
 <button type="button" onClick={()=>restart(count)}>{t.again}</button>
 </div>
 </div>;
}
