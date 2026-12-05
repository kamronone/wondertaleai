import {useEffect,useState} from "react";
import {advanceAnsweredRound} from "./story_game_progress";
import type {GameId} from "./story_game_rewards";
import {HEROES,heroRounds,type HeroId} from "./story_hero_game";
import type {GameLang} from "./story_mini_games";
const copy={
 ru:{title:"Угадай героя классической сказки",question:"Вопрос",hint:"Подсказка",correct:"Верно!",wrong:"Попробуй ещё раз!",next:"Дальше",finish:"Завершить",done:"Все герои угаданы!",again:"Новая игра"},
 uz:{title:"Klassik ertak qahramonini top",question:"Savol",hint:"Yordam",correct:"Toğri!",wrong:"Yana urinib kör!",next:"Keyingi",finish:"Yakunlaş",done:"Barça qahramonlar topildi!",again:"Yangi öyin"},
 en:{title:"Guess the classic story character",question:"Question",hint:"Hint",correct:"Correct!",wrong:"Try again!",next:"Next",finish:"Finish",done:"All characters found!",again:"New game"}
} as const;
export default function StoryHeroGame({lang,onComplete}:{lang:GameLang;onComplete:(game:GameId)=>void}){
 const t=copy[lang];
 const [rounds,setRounds]=useState(()=>heroRounds());
 const [index,setIndex]=useState(0),[wrong,setWrong]=useState<HeroId[]>([]),[solved,setSolved]=useState(false),[hint,setHint]=useState(false);
 const [missing,setMissing]=useState<HeroId[]>([]);
 const round=rounds[index];
 useEffect(()=>{if(index===rounds.length)onComplete("hero");},[index===rounds.length,onComplete]);
 function reset(){setRounds(heroRounds());setIndex(0);setWrong([]);setSolved(false);setHint(false);}
 function choose(id:HeroId){
  if(!round||solved||wrong.includes(id)||!round.choices.includes(id))return;
  if(id===round.answer)setSolved(true);
  else setWrong(prev=>prev.includes(id)?prev:[...prev,id]);
 }
 return <div className="story-hero-game">
 <strong>{t.title}</strong>
 {!round?<div role="status"><p>★ {t.done}</p><button type="button" onClick={reset}>{t.again}</button></div>:<>
 <div className="mini-game-progress"><span>{t.question} {index+1}/{rounds.length}</span><progress value={index+(solved?1:0)} max={rounds.length} aria-label={t.question}/></div>
 <p>{HEROES[round.answer].clue[lang]}</p>
 <div className="story-hero-choices">{round.choices.map(id=><button type="button" key={id} disabled={solved||wrong.includes(id)} aria-pressed={solved&&id===round.answer} onClick={()=>choose(id)}>
 {!missing.includes(id)&&<img src={"/images/classics/"+id+"/pages/page-1.png"} alt="" loading="lazy" onError={()=>setMissing(prev=>prev.includes(id)?prev:[...prev,id])}/>}
 <span>{HEROES[id].name[lang]}</span>
 {solved&&id===round.answer&&<span aria-hidden="true">✓</span>}
 </button>)}</div>
 <p role="status">{solved?t.correct:wrong.length?t.wrong:""}</p>
 {hint&&!solved&&<p>{HEROES[round.answer].hint[lang]}</p>}
 <div className="story-memory-actions">{solved?<button type="button" onClick={()=>{setIndex(i=>advanceAnsweredRound(i,index,rounds.length,solved));setWrong([]);setSolved(false);setHint(false);}}>{index===rounds.length-1?t.finish:t.next}</button>:<button type="button" aria-expanded={hint} onClick={()=>setHint(v=>!v)}>{t.hint}</button>}</div>
 </>}
 </div>;
}
