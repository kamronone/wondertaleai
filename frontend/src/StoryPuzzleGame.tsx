import {useEffect,useState} from "react";
import type {GameId} from "./story_game_rewards";
import {createPuzzle,solvedPuzzle,selectPuzzleTile,puzzleTilePosition,type PuzzleSize} from "./story_puzzle";
import {MEMORY_ART,type MemoryArt} from "./story_memory";
import type {GameLang} from "./story_mini_games";
const copy={
 ru:{picture:"Картинка",size:"Сложность",prompt:"Выбери два кусочка, чтобы поменять их местами.",hint:"Показать образец",hide:"Скрыть образец",again:"Новый пазл",piece:"Кусочек",position:"Место",moves:"Ходы",done:"Картинка собрана!",choose:"Выбери второй кусочек.",unavailable:"Картинка недоступна. Выбери другую.",loading:"Загружаем картинку…",retry:"Повторить загрузку",names:["Три поросёнка","Красная Шапочка","Золушка","Рапунцель"]},
 uz:{picture:"Rasm",size:"Qiyinlik",prompt:"Ikkita parçani tanlab, joyini almaştir.",hint:"Namunani körsatiş",hide:"Namunani yaşiriş",again:"Yangi pazl",piece:"Parça",position:"Joy",moves:"Yurişlar",done:"Rasm yiğildi!",choose:"Ikkinçi parçani tanla.",unavailable:"Rasm mavjud emas. Boşqasini tanla.",loading:"Rasm yuklanmoqda…",retry:"Qayta yuklaş",names:["Uç çöçqa","Qizil qalpoqça","Zoluşka","Rapunsel"]},
 en:{picture:"Picture",size:"Difficulty",prompt:"Choose two pieces to swap them.",hint:"Show reference",hide:"Hide reference",again:"New puzzle",piece:"Piece",position:"Position",moves:"Moves",done:"Picture completed!",choose:"Choose the second piece.",unavailable:"Picture unavailable. Choose another.",loading:"Loading picture…",retry:"Try loading again",names:["Three Little Pigs","Little Red Riding Hood","Cinderella","Rapunzel"]}
} as const;
export default function StoryPuzzleGame({lang,onComplete}:{lang:GameLang;onComplete:(game:GameId)=>void}){
 const t=copy[lang];
 const [art,setArt]=useState<MemoryArt>("three-pigs");
 const [state,setState]=useState(()=>createPuzzle(2));
 const [hint,setHint]=useState(false);
 const [missing,setMissing]=useState<MemoryArt[]>([]);
 const [loaded,setLoaded]=useState<MemoryArt[]>([]);
 const [attempt,setAttempt]=useState(0);
 const done=solvedPuzzle(state),available=!missing.includes(art),imageReady=available&&loaded.includes(art);
 useEffect(()=>{if(done&&imageReady)onComplete("puzzle");},[done,imageReady,onComplete]);
 useEffect(()=>{
  if(!available||imageReady)return;
  const timer=window.setTimeout(()=>setMissing(prev=>prev.includes(art)?prev:[...prev,art]),12000);
  return ()=>window.clearTimeout(timer);
 },[art,available,imageReady,attempt]);
 const url="/images/classics/"+art+"/pages/page-1.png";
 function retry(){setLoaded(prev=>prev.filter(id=>id!==art));setMissing(prev=>prev.filter(id=>id!==art));setAttempt(n=>n+1);}
 function reset(size:PuzzleSize){setState(createPuzzle(size));setHint(false);}
 return <div className="story-puzzle-game">
 <div className="puzzle-options">
 <label>{t.picture}<select value={art} onChange={e=>{const next=MEMORY_ART.find(a=>a===e.target.value);if(next){setArt(next);reset(state.size);}}}>{MEMORY_ART.map((id,i)=><option key={id} value={id}>{t.names[i]}</option>)}</select></label>
 <label>{t.size}<select value={state.size} onChange={e=>reset(e.target.value==="3"?3:2)}><option value={2}>2 × 2</option><option value={3}>3 × 3</option></select></label>
 </div>
 <p>{t.prompt}</p>
 {available&&<img key={art+":"+attempt} className="puzzle-image-probe" src={url} alt="" aria-hidden="true" onLoad={()=>setLoaded(prev=>prev.includes(art)?prev:[...prev,art])} onError={()=>setMissing(prev=>prev.includes(art)?prev:[...prev,art])}/>}
 {available&&!imageReady&&<p role="status">{t.loading}</p>}
 {imageReady?<div className="puzzle-board" style={{gridTemplateColumns:"repeat("+state.size+",minmax(0,1fr))"}}>
 {state.tiles.map((tile,index)=><button key={index} type="button" className="puzzle-tile" aria-pressed={state.selected===index} aria-label={t.position+" "+(index+1)+", "+t.piece+" "+(tile+1)} disabled={done||!imageReady} onClick={()=>setState(prev=>selectPuzzleTile(prev,index))} style={{backgroundImage:'url("'+url+'")',backgroundSize:(state.size*100)+"% "+(state.size*100)+"%",backgroundPosition:puzzleTilePosition(tile,state.size)}}/>)}
 </div>:!available?<div><p role="status">{t.unavailable}</p><button type="button" onClick={retry}>{t.retry}</button></div>:null}
 {hint&&imageReady&&<img className="puzzle-reference" src={url} alt={t.names[MEMORY_ART.indexOf(art)]}/>}
 <p role="status">{done?"★ "+t.done:state.selected!==null?t.choose:t.moves+": "+state.moves}</p>
 <div className="story-memory-actions"><button type="button" disabled={!imageReady} aria-expanded={hint} onClick={()=>setHint(v=>!v)}>{hint?t.hide:t.hint}</button><button type="button" onClick={()=>reset(state.size)}>{t.again}</button></div>
 </div>;
}
