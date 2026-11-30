import {useCallback,useMemo,useState} from "react";
import {advanceAnsweredRound} from "./story_game_progress";
import {availableGames,recordCompletion,gameRewards,type GameId} from "./story_game_rewards";
import {wordRounds,orderRounds,type GameLang} from "./story_mini_games";
import StoryMemoryGame from "./StoryMemoryGame";
import StoryPuzzleGame from "./StoryPuzzleGame";
import StoryHeroGame from "./StoryHeroGame";
const copy={
 ru:{title:"Игры после сказки",word:"Найди слово",memory:"Найди пару",puzzle:"Собери пазл",hero:"Угадай героя",order:"Что было раньше?",wordPrompt:"Какое слово встречалось в сказке?",orderPrompt:"Какой отрывок был раньше в книге?",good:"Верно!",tryAgain:"Попробуй ещё раз.",next:"Дальше",finish:"Завершить",done:"Все задания выполнены!",restart:"Играть снова",empty:"Для этой сказки пока нет заданий.",progress:"Задание",hint:"Вспомни начало истории."},
 uz:{title:"Ertakdan keyingi öyinlar",word:"Sözni top",memory:"Juftlikni top",puzzle:"Pazl yiğ",hero:"Qahramonni top",order:"Qaysi biri oldin?",wordPrompt:"Ertakda qaysi söz uçradi?",orderPrompt:"Kitobda qaysi parça oldin kelgan?",good:"Toğri!",tryAgain:"Yana urinib kör.",next:"Keyingi",finish:"Yakunlaş",done:"Barça vazifalar bajarildi!",restart:"Qayta öynaş",empty:"Bu ertak uçun hali vazifa yöq.",progress:"Vazifa",hint:"Hikoyaning boşini esla."},
 en:{title:"After-story games",word:"Find the word",memory:"Find a pair",puzzle:"Picture puzzle",hero:"Guess the hero",order:"Which came first?",wordPrompt:"Which word appeared in the story?",orderPrompt:"Which excerpt appeared earlier in the book?",good:"Correct!",tryAgain:"Try again.",next:"Next",finish:"Finish",done:"All challenges completed!",restart:"Play again",empty:"No challenges for this story yet.",progress:"Challenge",hint:"Remember the beginning of the story."}
} as const;
export default function StoryMiniGames({pages,lang,storyLang}:{pages:readonly {text:string}[];lang:GameLang;storyLang:GameLang}){
 const t=copy[lang],words=useMemo(()=>wordRounds(pages,storyLang),[pages,storyLang]),orders=useMemo(()=>orderRounds(pages),[pages]);
 const [mode,setMode]=useState<"word"|"order"|"memory"|"puzzle"|"hero">(words.length?"word":orders.length?"order":"memory");
 const available=useMemo(()=>availableGames(words.length,orders.length),[words.length,orders.length]);
 const [completed,setCompleted]=useState<readonly GameId[]>([]);
 const markComplete=useCallback((game:GameId)=>setCompleted(previous=>recordCompletion(previous,game,available)),[available]);
 const rewards=gameRewards(completed,available);
 const rewardCopy=({ru:{title:"Мои звёзды",note:"Награды этой игровой сессии",all:"Все доступные игры пройдены!",earned:"Звезда получена",pending:"Ещё не получена"},uz:{title:"Yulduzlarim",note:"Joriy öyin seansi mukofotlari",all:"Barça mavjud öyinlar yakunlandi!",earned:"Yulduz olindi",pending:"Hali olinmagan"},en:{title:"My stars",note:"Rewards for this game session",all:"All available games completed!",earned:"Star earned",pending:"Not earned yet"}} as const)[lang];
 const [index,setIndex]=useState(0),[wrong,setWrong]=useState<string[]>([]),[solved,setSolved]=useState(false);
 const total=mode==="word"?words.length:orders.length;
 const round=mode==="word"?words[index]:undefined,order=mode==="order"?orders[index]:undefined;
 const answer=round?.answer??order?.first;
 const choices=round?.choices??(order?(index%2?[order.first,order.second]:[order.second,order.first]):[]);
 function reset(next:"word"|"order"|"memory"|"puzzle"|"hero"){setMode(next);setIndex(0);setWrong([]);setSolved(false);}
 function choose(value:string){
  if(solved||wrong.includes(value)||!choices.includes(value))return;
  if(value===answer){setSolved(true);if((mode==="word"||mode==="order")&&index===total-1)markComplete(mode);}else setWrong(previous=>previous.includes(value)?previous:[...previous,value]);
 }
 return <section className="reading-word-game story-mini-games" aria-label={t.title}>
 <strong>{t.title}</strong>
 <div className="mini-game-modes" role="group" aria-label={t.title}>
 <button type="button" disabled={!words.length} aria-pressed={mode==="word"} onClick={()=>reset("word")}>{t.word}</button>
 <button type="button" disabled={!orders.length} aria-pressed={mode==="order"} onClick={()=>reset("order")}>{t.order}</button>
 <button type="button" aria-pressed={mode==="memory"} onClick={()=>reset("memory")}>{t.memory}</button>
 <button type="button" aria-pressed={mode==="puzzle"} onClick={()=>reset("puzzle")}>{t.puzzle}</button>
 <button type="button" aria-pressed={mode==="hero"} onClick={()=>reset("hero")}>{t.hero}</button>
 </div>
 {mode==="hero"?<StoryHeroGame lang={lang} onComplete={markComplete}/>:mode==="puzzle"?<StoryPuzzleGame lang={lang} onComplete={markComplete}/>:mode==="memory"?<StoryMemoryGame lang={lang} onComplete={markComplete}/>:!total?<p>{t.empty}</p>:index>=total?<div role="status"><p>★ {t.done}</p><button type="button" onClick={()=>reset(mode)}>{t.restart}</button></div>:<>
 <div className="mini-game-progress"><span>{t.progress} {index+1}/{total}</span><progress value={index+(solved?1:0)} max={total} aria-label={t.progress}/></div>
 <p>{mode==="word"?t.wordPrompt:t.orderPrompt}</p>
 <div className={mode==="word"?"reading-word-choices":"mini-game-order"}>{choices.map(value=><button type="button" key={value} disabled={solved||wrong.includes(value)} aria-pressed={solved&&value===answer} onClick={()=>choose(value)}>{value}{mode==="order"?"…":""}</button>)}</div>
 <p role="status">{solved?t.good:wrong.length?t.tryAgain:mode==="order"?t.hint:""}</p>
 {solved&&<button type="button" onClick={()=>{setIndex(i=>advanceAnsweredRound(i,index,total,solved));setWrong([]);setSolved(false);}}>{index===total-1?t.finish:t.next}</button>}
 </>}
 <div className="story-game-rewards">
 <div className="story-game-reward-heading"><strong>{rewardCopy.title}</strong><span role="status">{rewards.count}/{rewards.total}</span></div>
 <progress value={rewards.count} max={rewards.total} aria-label={rewardCopy.title}/>
 <div className="story-game-stars">{rewards.entries.map(entry=><span key={entry.id} className={entry.earned?"earned":""} aria-label={t[entry.id]+": "+(entry.earned?rewardCopy.earned:rewardCopy.pending)}><span aria-hidden="true">{entry.earned?"★":"☆"}</span><small>{t[entry.id]}</small></span>)}</div>
 <p>{rewards.all?rewardCopy.all:rewardCopy.note}</p>
 </div>
 </section>;
}
