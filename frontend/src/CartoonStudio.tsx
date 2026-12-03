import {useEffect,useMemo,useRef,useState} from "react";
import {ChevronLeft,ChevronRight,ChevronUp,ChevronDown,Check,Download,Pause,Play,RotateCcw,Volume2,VolumeX} from "lucide-react";
import {classics} from "./classics";
import ClassicFilm,{hasClassicFilm} from "./ClassicFilm";
import {listOfflineFilmIds} from "./cartoon_offline";
import type {Lang} from "./i18n";
import {buildClassicCartoon,nextCartoonScene,sceneDuration} from "./cartoon_storyboard";
import type {CartoonScene} from "./cartoon_storyboard";
import {preferredStoryVoice,voicesForStoryLanguage,STORY_SPEECH_LOCALE} from "./reader_voice_choices";
import {CARTOON_RATES,validCartoonRate,shouldAdvanceCartoon,type CartoonRate} from "./cartoon_voice_settings";
import {montageFrame,type MontageMotion} from "./montage_motion";
import {createMontageBuffer} from "./montage_recording_buffer";
import SessionMontageLibrary,{montageLibraryCopy,addSessionMontage,type SessionMontage} from "./SessionMontageLibrary";
import {initialSceneEdits,moveScene,setSceneDuration,applySceneEdits,editedSceneSeconds,type ExportScene} from "./cartoon_scene_editor";
import "./cartoon-studio.css";
import "./cartoon-scene-editor.css";
import CartoonNarration from "./CartoonNarration";
import {prepareNarration,playNarration,prepareSceneNarrations,narrationSyncRate,NarrationTimingError,MAX_SCENE_NARRATION_SECONDS,MAX_SCENE_NARRATION_BYTES} from "./cartoon_narration";

const filmModeLabels={
 ru:{film:"Мультфильмы",storyboard:"Сцены сказок",label:"Режим просмотра",catalog:"Готовые мультфильмы"},
 uz:{film:"Multfilmlar",storyboard:"Ertak sahnalari",label:"Tomoşa rejimi",catalog:"Tayyor multfilmlar"},
 en:{film:"Films",storyboard:"Story scenes",label:"Viewing mode",catalog:"Available films"}
} as const;

const filmedStories=classics.filter(story=>hasClassicFilm(story.id));

const copy={
 ru:{title:"Студия мультфильмов",intro:"Мультфильмы и сцены любимых сказок",note:"Сцены с иллюстрациями и озвучкой устройства.",choose:"Выберите сказку",play:"Смотреть",pause:"Пауза",next:"Далее",restart:"Сначала",scene:"Сцена",voice:"Озвучивание",silent:"Без звука",noVoice:"На устройстве нет подходящего локального голоса. Доступны субтитры.",finished:"Конец сказки",previous:"Предыдущая сцена",nextScene:"Следующая сцена",transcript:"Текст сцены"},
 uz:{title:"Multfilm studiyasi",intro:"Sevimli ertaklaringizni tomoşa qiling",note:"Rasmli sahnalarni qurilma ovozi bilan tinglang.",choose:"Ertakni tanlang",play:"Tomoşa qiliş",pause:"Pauza",next:"Keyingi",restart:"Boşidan",scene:"Sahna",voice:"Ovozli öqiş",silent:"Ovozsiz",noVoice:"Qurilmada mos mahalliy ovoz yöq. Subtitrlar mavjud.",finished:"Ertak tugadi",previous:"Oldingi sahna",nextScene:"Keyingi sahna",transcript:"Sahna matni"},
 en:{title:"Cartoon studio",intro:"Films and scenes from your favorite stories",note:"Illustrated scenes with on-device narration.",choose:"Choose a story",play:"Watch",pause:"Pause",next:"Next",restart:"Restart",scene:"Scene",voice:"Narration",silent:"Muted",noVoice:"No matching on-device voice is available. Captions remain available.",finished:"The end",previous:"Previous scene",nextScene:"Next scene",transcript:"Scene text"}
} as const;

type LocalCartoonBook={id:string;title:string;pages:{number:number;text:string;image_url:string}[];language?:Lang};
const personalCopy={
 ru:{personal:"Мои сказки",classic:"Классические сказки",note:"Персональная раскадровка: иллюстрации и локальная озвучка. Это не AI-видео.",empty:"Создайте сказку в конструкторе, чтобы посмотреть её сцены."},
 uz:{personal:"Mening ertaklarim",classic:"Klassik ertaklar",note:"Şaxsiy sahnalar: rasmlar va mahalliy ovoz. Bu AI video emas.",empty:"Sahnalarni tomoşa qiliş uçun ertak yarating."},
 en:{personal:"My stories",classic:"Classic stories",note:"Personal storyboard with illustrations and local narration. Not AI-generated video.",empty:"Create a story to watch its scenes."}
} as const;
const safeLocalArt=(url:string)=>/^\/images\/[a-z0-9/_-]+\.(?:webp|png|jpe?g)$/i.test(url)&&!url.includes("..")?url:"/images/wondertale-hero.webp";

const exportCopy={
 ru:{save:"Сохранить видеоряд",cancel:"Отменить экспорт",note:"Видеоряд с музыкой и записью голоса по желанию. Системная озвучка не записывается.",error:"Не удалось создать видео.",unsupported:"Экспорт видео не поддерживается этим браузером.",ready:"Видео готово",download:"Скачать видео"},
 uz:{save:"Videoni saqlaş",cancel:"Bekor qiliş",note:"Musiqa va ovoz yozuvi ixtiyoriy. Tizim ovozi yozilmaydi.",error:"Video yaratib bölmadi.",unsupported:"Brauzer video eksportini qöllamaydi.",ready:"Video tayyor",download:"Videoni yuklaş"},
 en:{save:"Create video",cancel:"Cancel export",note:"Montage with optional music and voice recording. System narration is not recorded.",error:"Could not create video.",unsupported:"Video export is not supported by this browser.",ready:"Video ready",download:"Download video"}
} as const;

const exportSettings={
 ru:{duration:"Длительность сцены",seconds:"сек.",auto:"По тексту",captions:"Субтитры",estimated:"Примерная длительность",preview:"Предпросмотр",on:"Включены",off:"Выключены"},
 uz:{duration:"Sahna davomiyligi",seconds:"son.",auto:"Matn böyiça",captions:"Subtitrlar",estimated:"Tahminiy davomiylik",preview:"Oldindan köriş",on:"Yoqilgan",off:"Öçirilgan"},
 en:{duration:"Scene duration",seconds:"sec.",auto:"Reading time",captions:"Captions",estimated:"Estimated duration",preview:"Preview",on:"On",off:"Off"}
} as const;
const motionCopy={ru:{label:"Движение камеры",still:"Без эффектов",cinematic:"Плавные переходы"},uz:{label:"Kamera harakati",still:"Effektsiz",cinematic:"Silliq ötişlar"},en:{label:"Camera motion",still:"No effects",cinematic:"Smooth transitions"}} as const;
type ExportDuration=3|6|10|"auto";
function exportSceneSeconds(scene:ExportScene,duration:ExportDuration):number{
 return editedSceneSeconds(scene,duration);
}
function captionPages(ctx:CanvasRenderingContext2D,text:string):string[][]{
 ctx.font="bold 21px sans-serif";
 const words=text.replace(/\s+/gu," ").trim().split(" ").filter(Boolean);
 const lines:string[]=[];let line="";
 for(const word of words){
  const candidate=line?line+" "+word:word;
  if(ctx.measureText(candidate).width<=580){line=candidate;continue;}
  if(line){lines.push(line);line="";}
  for(const char of Array.from(word)){
   if(ctx.measureText(line+char).width>580&&line){lines.push(line);line="";}
   line+=char;
  }
 }
 if(line)lines.push(line);
 const pages:string[][]=[];
 for(let i=0;i<lines.length;i+=3)pages.push(lines.slice(i,i+3));
 return pages;
}
const musicCopy={
 ru:{label:"Фоновая музыка",quiet:"Тихая",normal:"Обычная",volume:"Громкость музыки",unsupported:"Запись музыки недоступна в этом браузере.",off:"Без музыки"},
 uz:{label:"Fon musiqasi",quiet:"Past",normal:"Odatiy",volume:"Musiqa balandligi",unsupported:"Brauzer musiqa yozişni qöllamaydi.",off:"Musiqasiz"},
 en:{label:"Background music",quiet:"Quiet",normal:"Normal",volume:"Music volume",unsupported:"Music recording is unavailable in this browser.",off:"No music"}
} as const;
type MusicLevel="off"|"quiet"|"normal";
function localVideoFormat(withMusic=false){
 if(typeof MediaRecorder==="undefined"||typeof HTMLCanvasElement==="undefined"||typeof HTMLCanvasElement.prototype.captureStream!=="function")return null;
 if(withMusic&&typeof AudioContext==="undefined")return null;
 const formats=withMusic?["video/mp4;codecs=avc1.42E01E,mp4a.40.2","video/webm;codecs=vp8,opus","video/webm;codecs=vp9,opus","video/mp4","video/webm"]:["video/mp4","video/webm;codecs=vp9","video/webm;codecs=vp8","video/webm"];
 return formats.find(type=>MediaRecorder.isTypeSupported(type))??null;
}
/** Original, locally synthesized instrumental loop. No microphone, network or speaker output. */
function scheduleStoryMusic(audio:AudioContext,destination:MediaStreamAudioDestinationNode,level:Exclude<MusicLevel,"off">,seconds:number){
 const melody=audio.createOscillator(),bass=audio.createOscillator();
 const lead=audio.createGain(),low=audio.createGain(),mix=audio.createGain();
 melody.type="sine";bass.type="triangle";
 melody.connect(lead).connect(mix);bass.connect(low).connect(mix);mix.connect(destination);
 mix.gain.value=level==="quiet"?.08:.16;
 lead.gain.value=0;low.gain.value=0;
 const notes=[72,76,79,76,74,77,81,77,76,79,84,79,71,74,79,74];
 const roots=[48,50,52,43];
 const hz=(note:number)=>440*Math.pow(2,(note-69)/12);
 const start=audio.currentTime+.03,step=.5;
 const length=Math.min(900,Math.max(1,seconds));
 for(let i=0;i<Math.ceil(length/step);i++){
  const at=start+i*step;
  melody.frequency.setValueAtTime(hz(notes[i%notes.length]),at);
  lead.gain.setValueAtTime(0,at);
  lead.gain.linearRampToValueAtTime(.5,at+.045);
  lead.gain.linearRampToValueAtTime(0,at+.46);
  if(i%4===0){
   bass.frequency.setValueAtTime(hz(roots[Math.floor(i/4)%roots.length]),at);
   low.gain.setValueAtTime(0,at);
   low.gain.linearRampToValueAtTime(.22,at+.12);
   low.gain.linearRampToValueAtTime(0,at+1.85);
  }
 }
 melody.start(start);bass.start(start);
 melody.stop(start+length+.1);bass.stop(start+length+.1);
}
function localVideoImage(url:string,signal:AbortSignal):Promise<HTMLImageElement>{
 return new Promise((resolve,reject)=>{
  if(signal.aborted){reject(new Error("Cancelled"));return;}
  const img=new Image();
  const finish=(error?:Error)=>{window.clearTimeout(timeout);signal.removeEventListener("abort",abort);img.onload=null;img.onerror=null;if(error){img.src="";reject(error);}else resolve(img);};
  const abort=()=>finish(new Error("Cancelled"));
  const timeout=window.setTimeout(()=>finish(new Error("Image timeout")),10000);
  signal.addEventListener("abort",abort,{once:true});
  img.onload=()=>finish();img.onerror=()=>finish(new Error("Image unavailable"));img.src=safeLocalArt(url);
 });
}
function waitFrame(ms:number,signal:AbortSignal):Promise<void>{
 return new Promise((resolve,reject)=>{
  if(signal.aborted){reject(new Error("Cancelled"));return;}
  const abort=()=>{window.clearTimeout(timer);reject(new Error("Cancelled"));};
  const timer=window.setTimeout(()=>{signal.removeEventListener("abort",abort);resolve();},ms);
  signal.addEventListener("abort",abort,{once:true});
 });
}
async function recordLocalMontage(scenes:ExportScene[],duration:ExportDuration,captions:boolean,music:MusicLevel,signal:AbortSignal,onProgress:(n:number)=>void,motion:MontageMotion="still",narration:Blob|null=null,sceneClips:ReadonlyMap<number,Blob>=new Map()):Promise<Blob>{
 if(narration&&sceneClips.size)throw Error("Choose one narration mode");
 const withAudio=music!=="off"||Boolean(narration)||sceneClips.size>0;
 const mime=localVideoFormat(withAudio);
 if(!mime||!scenes.length||scenes.length>20||signal.aborted)throw new Error("Unavailable");
 const canvas=document.createElement("canvas");canvas.width=640;canvas.height=480;
 const ctx=canvas.getContext("2d");if(!ctx)throw new Error("Canvas unavailable");
 const stream=canvas.captureStream(24);
 let recorder:MediaRecorder|null=null;
 let buffer:ReturnType<typeof createMontageBuffer>|null=null;
 const frames:HTMLCanvasElement[]=[];
 let audio:AudioContext|null=null;
 let destination:MediaStreamAudioDestinationNode|null=null;
 let narrationBuffer:AudioBuffer|null=null;
 let sceneBuffers=new Map<number,AudioBuffer>();
 const totalSeconds=scenes.reduce((sum,item)=>sum+exportSceneSeconds(item,duration),0);
 try{
  if(withAudio){
   audio=new AudioContext();
   destination=audio.createMediaStreamDestination();
   await Promise.race([audio.resume(),waitFrame(5000,signal).then(()=>{throw new Error("Audio unavailable");})]);
   if(signal.aborted||audio.state!=="running")throw new Error("Audio unavailable");
   destination.stream.getAudioTracks().forEach(track=>stream.addTrack(track));
   if(narration)narrationBuffer=await prepareNarration(audio,narration);
   if(sceneClips.size)sceneBuffers=await prepareSceneNarrations(audio,sceneClips,scenes.map(scene=>scene.number),signal);
   // Validate every recording before opening the video recorder.
   if(narrationBuffer)narrationSyncRate(narrationBuffer.duration,totalSeconds);
   for(const scene of scenes){const clip=sceneBuffers.get(scene.number);if(clip)narrationSyncRate(clip.duration,exportSceneSeconds(scene,duration));}
   if(signal.aborted||document.hidden)throw new Error("Cancelled");
  }
  recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:1200000,...(withAudio?{audioBitsPerSecond:96000}:{})});
  const active=recorder;const recordingBuffer=createMontageBuffer();buffer=recordingBuffer;
  let recordingError:Error|null=null;
  const output=new Promise<Blob>((resolve,reject)=>{
   const fail=(error:Error)=>{
    recordingError=error;recordingBuffer.discard();reject(error);
    try{if(active.state!=="inactive")active.stop();}catch{/* Already stopped. */}
   };
   active.ondataavailable=e=>{if(recordingError||signal.aborted)return;try{recordingBuffer.append(e.data);}catch{fail(new Error("Recording size exceeded"));}};
   active.onerror=()=>fail(new Error("Recording failed"));
   active.onstop=()=>{
    if(recordingError)return;
    try{if(signal.aborted)throw new Error("Cancelled");resolve(recordingBuffer.finish(active.mimeType||mime));}
    catch{fail(new Error("Incomplete video"));}
   };
  });
  void output.catch(()=>{});
  // Decode all frames before recording so network delays do not extend the video.
  for(const scene of scenes){
   if(signal.aborted||document.hidden)throw new Error("Cancelled");
   let image:HTMLImageElement;
   try{image=await localVideoImage(scene.image,signal);}catch{if(signal.aborted)throw new Error("Cancelled");image=await localVideoImage("/images/wondertale-hero.webp",signal);}
   try{
    if(!image.naturalWidth||!image.naturalHeight)throw new Error("Invalid image");
    const frame=document.createElement("canvas");frame.width=640;frame.height=480;
    frames.push(frame);
    const frameCtx=frame.getContext("2d");if(!frameCtx)throw new Error("Canvas unavailable");
    const scale=Math.min(640/image.naturalWidth,480/image.naturalHeight);
    const w=image.naturalWidth*scale,h=image.naturalHeight*scale;
    frameCtx.fillStyle="#201849";frameCtx.fillRect(0,0,640,480);
    frameCtx.drawImage(image,(640-w)/2,(480-h)/2,w,h);
   }finally{image.removeAttribute("src");}
  }
  for(let i=0;i<scenes.length;i++){
   if(signal.aborted||document.hidden)throw new Error("Cancelled");
   if(audio&&audio.state!=="running")throw new Error("Audio interrupted");
   if(recordingError)throw recordingError;
   const scene=scenes[i],frame=frames[i];
   const seconds=exportSceneSeconds(scene,duration);
   const pages=captions?captionPages(ctx,scene.text):[];
   const started=performance.now();
   const draw=()=>{
    const fraction=Math.min(.999,Math.max(0,(performance.now()-started)/(seconds*1000)));
    const camera=montageFrame(fraction,i,motion);
    ctx.globalAlpha=1;
    ctx.drawImage(frame,camera.x,camera.y,camera.width,camera.height);
    if(camera.previousOpacity>0&&i>0){
     ctx.globalAlpha=camera.previousOpacity;
     ctx.drawImage(frames[i-1],0,0);
     ctx.globalAlpha=1;
    }
    if(pages.length){
     const lines=pages[Math.floor(fraction*pages.length)];
     ctx.fillStyle="rgba(20,16,34,.9)";ctx.fillRect(0,480-lines.length*28-22,640,lines.length*28+22);
     ctx.font="bold 21px sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillStyle="#fff";
     lines.forEach((line,i)=>ctx.fillText(line,320,480-lines.length*28-8+i*28,580));
    }
   };
   draw();
   if(i===0){
    active.start(1000);
    if(audio&&destination&&music!=="off")scheduleStoryMusic(audio,destination,music,totalSeconds+2);
    if(audio&&destination&&narrationBuffer)playNarration(audio,destination,narrationBuffer,totalSeconds,true);
   }
   const clip=sceneBuffers.get(scene.number);
   const stopSceneNarration=audio&&destination&&clip?playNarration(audio,destination,clip,seconds,true):undefined;
   const refresh=window.setInterval(draw,motion==="cinematic"?42:100);
   try{await waitFrame(seconds*1000,signal);}
   finally{window.clearInterval(refresh);stopSceneNarration?.();}
   sceneBuffers.delete(scene.number);
   if(i>0){frames[i-1].width=0;frames[i-1].height=0;}
   if(audio&&audio.state!=="running")throw new Error("Audio interrupted");
   if(recordingError)throw recordingError;
   if(active.state!=="recording")throw new Error("Recording stopped early");
   onProgress(Math.min(99,Math.round((i+1)/scenes.length*100)));
  }
  if(signal.aborted||document.hidden||active.state!=="recording")throw new Error("Cancelled");
  recordingBuffer.allowFinish();
  active.stop();
  const finalize=new AbortController();
  const stopFinalize=()=>finalize.abort();
  signal.addEventListener("abort",stopFinalize,{once:true});
  try{
   if(signal.aborted)throw new Error("Cancelled");
   const blob=await Promise.race([output,waitFrame(15000,finalize.signal).then(()=>{throw new Error("Recording finalization timeout");})]);
   if(signal.aborted)throw new Error("Cancelled");
   onProgress(100);
   return blob;
  }finally{signal.removeEventListener("abort",stopFinalize);finalize.abort();}
 }finally{
  if(recorder){recorder.ondataavailable=null;recorder.onerror=null;recorder.onstop=null;}
  buffer?.discard();
  try{if(recorder&&recorder.state!=="inactive")recorder.stop();}catch{/* Already stopped by the browser. */}
  stream.getTracks().forEach(track=>track.stop());
  sceneBuffers.clear();narrationBuffer=null;
  for(const frame of frames){frame.width=0;frame.height=0;}
  frames.length=0;canvas.width=0;canvas.height=0;
  if(audio)await audio.close().catch(()=>{});
 }
}
const sceneEditorCopy={
 ru:{title:"Редактор сцен",note:"Изменения применяются только к экспортируемому видео.",reset:"Сбросить",up:"Выше",down:"Ниже",scene:"Сцена",default:"Общая длительность"},
 uz:{title:"Sahna muharriri",note:"Özgarişlar faqat eksport qilinadigan videoga ta’sir qiladi.",reset:"Tiklaş",up:"Yuqoriga",down:"Pastga",scene:"Sahna",default:"Umumiy davomiylik"},
 en:{title:"Scene editor",note:"Changes apply only to the exported video.",reset:"Reset",up:"Move up",down:"Move down",scene:"Scene",default:"Global duration"}
} as const;
function StoryboardVideoExport({scenes,lang,onStart,onSaveFilm,films}:{scenes:CartoonScene[];lang:Lang;onStart:()=>void;onSaveFilm:(blob:Blob)=>void;films:readonly SessionMontage[]}){
 const t=exportCopy[lang];
 const controller=useRef<AbortController|null>(null);
 const objectUrl=useRef<string|null>(null);
 const [busy,setBusy]=useState(false);
 const [progress,setProgress]=useState(0);
 const [error,setError]=useState(false);
 const [timingError,setTimingError]=useState(false);
 const [result,setResult]=useState<{url:string;ext:string;blob:Blob}|null>(null);
 const supported=Boolean(localVideoFormat());
 const settings=exportSettings[lang];
 const [duration,setDuration]=useState<ExportDuration>(6);
 const [captions,setCaptions]=useState(true);
 const [music,setMusic]=useState<MusicLevel>("off");
 const [motion,setMotion]=useState<MontageMotion>("still");
 const [narration,setNarration]=useState<Blob|null>(null);
 const [narrationMode,setNarrationMode]=useState<"whole"|"scenes">("whole");
 const [sceneClips,setSceneClips]=useState<Map<number,Blob>>(()=>new Map());
 const [narrationScene,setNarrationScene]=useState<number|null>(null);
 const [clipLimit,setClipLimit]=useState(false);
 const [recording,setRecording]=useState(false);
 const motionLabels=motionCopy[lang];
 const supportsMusic=Boolean(localVideoFormat(true));
 const audioLabels=musicCopy[lang];
 const [edits,setEdits]=useState(()=>initialSceneEdits(scenes));
 const edited=applySceneEdits(scenes,edits);
 const editor=sceneEditorCopy[lang];
 const voiceMode={ru:{label:"Режим озвучки",whole:"Весь мультфильм",scenes:"По сценам",choose:"Сцена для записи",saved:"Записано",limit:"Лимит записей исчерпан. Удалите лишние записи.",note:"Голос привязан к сцене. Небольшое превышение длительности компенсируется ускорением до 10%. Слишком длинную запись нужно заменить или увеличить сцену."},uz:{label:"Ovoz rejimi",whole:"Butun multfilm",scenes:"Sahnalar böyiça",choose:"Yozuv uçun sahna",saved:"Yozilgan",limit:"Yozuv limiti tugadi. Ortiqça yozuvlarni öçiring.",note:"Ovoz sahnaga boğlangan. Yozuv biroz uzun bölsa, tezligi 10% gaça oşiriladi. Juda uzun yozuvni almaştiring yoki sahnani uzaytiring."},en:{label:"Narration mode",whole:"Entire film",scenes:"Per scene",choose:"Scene to record",saved:"Recorded",limit:"Recording limit reached. Delete unused recordings.",note:"Clips follow their scenes. Small overruns are sped up by up to 10%. Extend the scene or replace longer recordings."}}[lang];
 const selectedScene=edited.find(scene=>scene.number===narrationScene)??edited[0];
 const activeClips=narrationMode==="scenes"?new Map(edited.flatMap(scene=>{const clip=sceneClips.get(scene.number);return clip?[[scene.number,clip] as const]:[];})):new Map<number,Blob>();
 const activeNarration=narrationMode==="whole"?narration:null;
 const total=edited.reduce((sum,scene)=>sum+exportSceneSeconds(scene,duration),0);
 const totalLabel=Math.floor(total/60)+":"+String(total%60).padStart(2,"0");
 useEffect(()=>{
  if(objectUrl.current){URL.revokeObjectURL(objectUrl.current);objectUrl.current=null;}
  setResult(null);setError(false);setTimingError(false);setProgress(0);
 },[scenes,duration,captions,music,motion,narration,narrationMode,sceneClips,edits]);
 useEffect(()=>{
  const hide=()=>{if(document.hidden)controller.current?.abort();};
  document.addEventListener("visibilitychange",hide);
  return ()=>{document.removeEventListener("visibilitychange",hide);controller.current?.abort();controller.current=null;if(objectUrl.current)URL.revokeObjectURL(objectUrl.current);};
 },[]);
 async function save(){
  if(controller.current||!supported||!scenes.length||recording||((activeNarration||activeClips.size>0)&&!supportsMusic))return;
  onStart();setBusy(true);setProgress(0);setError(false);setTimingError(false);setResult(null);
  if(objectUrl.current){URL.revokeObjectURL(objectUrl.current);objectUrl.current=null;}
  const job=new AbortController();controller.current=job;
  try{
   const blob=await recordLocalMontage(edited,duration,captions,music,job.signal,n=>{if(controller.current===job)setProgress(n);},motion,activeNarration,activeClips);
   if(controller.current!==job||job.signal.aborted)return;
   const url=URL.createObjectURL(blob);objectUrl.current=url;setResult({url,ext:blob.type.startsWith("video/mp4")?"mp4":"webm",blob});
  }catch(reason){if(controller.current===job&&!job.signal.aborted){if(reason instanceof NarrationTimingError)setTimingError(true);else setError(true);}}
  finally{if(controller.current===job){controller.current=null;setBusy(false);}}
 }
 return <section className="cartoon-export" aria-label={t.save}>
  <div className="cartoon-export-heading">
   <h2>{t.save}</h2>
   {supported&&<span className="cartoon-export-time" aria-label={settings.estimated+": "+totalLabel}>{totalLabel}</span>}
  </div>
  <p className="cartoon-notice">{supported?t.note:t.unsupported}</p>
  {supported&&<div className="cartoon-export-settings">
   <div className="cartoon-export-options">
   <label className="cartoon-select">{settings.duration}
    <select disabled={busy||recording} value={duration} onChange={e=>setDuration(e.target.value==="auto"?"auto":Number(e.target.value) as ExportDuration)}>
     {[3,6,10].map(value=><option key={value} value={value}>{value} {settings.seconds}</option>)}
     <option value="auto">{settings.auto}</option>
    </select>
   </label>
   <label className="cartoon-export-check">
    <input type="checkbox" checked={captions} disabled={busy||recording} onChange={e=>setCaptions(e.target.checked)}/>{settings.captions}
   </label>
   <label className="cartoon-select">{motionLabels.label}
    <select disabled={busy||recording} value={motion} onChange={e=>setMotion(e.target.value==="cinematic"?"cinematic":"still")}>
     <option value="still">{motionLabels.still}</option><option value="cinematic">{motionLabels.cinematic}</option>
    </select>
   </label>
   <label className="cartoon-select">{audioLabels.label}
    <select disabled={busy||recording||!supportsMusic} value={music} onChange={e=>setMusic(e.target.value as MusicLevel)}>
     <option value="off">{audioLabels.off}</option>
     <option value="quiet">{audioLabels.quiet}</option>
     <option value="normal">{audioLabels.normal}</option>
    </select>
   </label>
   </div>
   {!supportsMusic&&<p className="cartoon-notice">{audioLabels.unsupported}</p>}
   <details className="wt-scene-editor">
    <summary>{editor.title} <span>{edited.length}</span></summary>
    <p className="cartoon-notice">{editor.note}</p>
    <div className="wt-scene-list">
     {edited.map((scene,i)=><div className="wt-scene-row" key={scene.number}>
      <img src={safeLocalArt(scene.image)} alt="" width={42} height={42} loading="lazy"/>
      <div className="wt-scene-info"><strong>{i+1}. {editor.scene} {scene.number}</strong>
       <select aria-label={editor.scene+" "+scene.number+" · "+settings.duration} disabled={busy||recording} value={scene.durationOverride??"default"} onChange={e=>{const value=e.target.value;setEdits(prev=>setSceneDuration(prev,scene.number,value==="default"?null:value==="auto"?"auto":Number(value) as 3|6|10));}}>
        <option value="default">{editor.default}</option>
        {[3,6,10].map(n=><option key={n} value={n}>{n} {settings.seconds}</option>)}
        <option value="auto">{settings.auto}</option>
       </select>
      </div>
      <button type="button" className="icon-button" disabled={busy||recording||i===0} aria-label={editor.up+" · "+editor.scene+" "+scene.number} onClick={()=>setEdits(prev=>moveScene(prev,i,-1))}><ChevronUp size={16}/></button>
      <button type="button" className="icon-button" disabled={busy||recording||i===edited.length-1} aria-label={editor.down+" · "+editor.scene+" "+scene.number} onClick={()=>setEdits(prev=>moveScene(prev,i,1))}><ChevronDown size={16}/></button>
     </div>)}
    </div>
    <button type="button" className="secondary-button wt-scene-reset" disabled={busy||recording} onClick={()=>setEdits(initialSceneEdits(scenes))}>{editor.reset}</button>
   </details>
   {supportsMusic&&<label className="cartoon-select">{voiceMode.label}<select disabled={busy||recording} value={narrationMode} onChange={e=>{setNarrationMode(e.target.value==="scenes"?"scenes":"whole");setClipLimit(false);}}><option value="whole">{voiceMode.whole}</option><option value="scenes">{voiceMode.scenes}</option></select></label>}
   {supportsMusic&&narrationMode==="whole"&&<CartoonNarration key="whole" lang={lang} disabled={busy} blob={narration} onChange={setNarration} onStart={onStart} onActivity={setRecording}/>}
   {supportsMusic&&narrationMode==="scenes"&&selectedScene&&<>
    <label className="cartoon-select">{voiceMode.choose}<select disabled={busy||recording} value={selectedScene.number} onChange={e=>{setNarrationScene(Number(e.target.value));setClipLimit(false);}}>{edited.map(scene=><option key={scene.number} value={scene.number}>{editor.scene} {scene.number}{sceneClips.has(scene.number)?" ✓":""}</option>)}</select></label>
    <p className="cartoon-notice">{voiceMode.saved}: {activeClips.size}/{edited.length}</p>
    <CartoonNarration key={"scene:"+selectedScene.number} lang={lang} disabled={busy} blob={sceneClips.get(selectedScene.number)??null} maxSeconds={Math.min(MAX_SCENE_NARRATION_SECONDS,exportSceneSeconds(selectedScene,duration))} sceneText={selectedScene.text} onChange={blob=>{const next=new Map(sceneClips);if(blob)next.set(selectedScene.number,blob);else next.delete(selectedScene.number);if([...next.values()].reduce((sum,clip)=>sum+clip.size,0)>MAX_SCENE_NARRATION_BYTES){setClipLimit(true);return;}setClipLimit(false);setSceneClips(next);}} onStart={onStart} onActivity={setRecording}/>
    <p className="cartoon-notice">{voiceMode.note}</p>{clipLimit&&<p role="alert" className="cartoon-notice">{voiceMode.limit}</p>}
   </>}
   {activeNarration&&<p className="cartoon-notice">{({ru:"Голос звучит с начала видео. Допускается ускорение до 10%, без обрезки речи.",uz:"Ovoz video boşidan ešitiladi. Ovoz kesilmaydi, tezlik 10% gaça oşiriladi.",en:"Voice starts at the beginning. Playback may speed up by up to 10% without trimming."} as const)[lang]}</p>}
  </div>}
  {supported&&<button type="button" className="secondary-button cartoon-offline-button cartoon-export-action" disabled={recording} onClick={()=>busy?controller.current?.abort():void save()}>{busy?t.cancel:t.save}</button>}
  {busy&&<div className="cartoon-export-progress"><progress max={100} value={progress} aria-label={t.save}/><span aria-hidden="true">{progress}%</span></div>}
  {timingError&&<p className="cartoon-notice" role="alert">{({ru:"Запись слишком длинная. Увеличьте длительность видео или сцены либо запишите голос заново.",uz:"Yozuv juda uzun. Video yoki sahna davomiyligini uzaytiring yoki ovozni qayta yozing.",en:"Recording is too long. Extend the video or scene, or record the voice again."} as const)[lang]}</p>}
  {error&&<p className="cartoon-notice" role="alert">{t.error}</p>}
  {result&&<div className="cartoon-export-result"><p className="cartoon-notice" role="status">{t.ready}</p><video aria-label={settings.preview} src={result.url} controls playsInline preload="metadata"/><a className="secondary-button cartoon-offline-button cartoon-export-action" href={result.url} download={"ertakcha-story."+result.ext}>{t.download}</a>
   <button type="button" className="secondary-button cartoon-offline-button cartoon-export-action" disabled={addSessionMontage(films,{id:"candidate",title:"",blob:result.blob})===films} onClick={()=>onSaveFilm(result.blob)}>{films.some(film=>film.blob===result.blob)?montageLibraryCopy[lang].added:montageLibraryCopy[lang].add}</button>
   {!films.some(film=>film.blob===result.blob)&&addSessionMontage(films,{id:"candidate",title:"",blob:result.blob})===films&&<p role="status" className="cartoon-notice">{montageLibraryCopy[lang].limit}</p>}
  </div>}
 </section>;
}

export default function CartoonStudio({lang,localBooks=[]}:{lang:Lang;localBooks?:readonly LocalCartoonBook[]}){
 const t=copy[lang];
 const [id,setId]=useState("three-pigs");
 const [sessionFilms,setSessionFilms]=useState<readonly SessionMontage[]>([]);
 const filmSequence=useRef(0);
 const [downloads,setDownloads]=useState<Set<string>>(()=>new Set());
 const [downloadRevision,setDownloadRevision]=useState(0);
 const canChooseInitialFilm=useRef(true);
 const [view,setView]=useState<"film"|"storyboard">("film");
 const modeLabels=filmModeLabels[lang];
 const downloadedLabel={ru:"Скачано",uz:"Yuklangan",en:"Downloaded"}[lang];
 const personal=localBooks.find(book=>id==="book:"+book.id);
 const narrationLang=personal?.language??lang;
 const selectedTitle=personal?.title??classics.find(classic=>classic.id===id)?.title[lang]??t.scene;
 const scenes=useMemo<CartoonScene[]>(()=>personal?personal.pages.slice(0,20).map((page,i)=>({
  number:i+1,text:page.text,image:safeLocalArt(page.image_url),animation:null,fallback:"/images/wondertale-hero.webp",seconds:sceneDuration(page.text)
 })):buildClassicCartoon(id,lang),[personal,id,lang]);
 const [index,setIndex]=useState(0);
 const [playing,setPlaying]=useState(false);
 const [muted,setMuted]=useState(false);
 const [ended,setEnded]=useState(false);
 const [voiceMissing,setVoiceMissing]=useState(false);
 const [voices,setVoices]=useState<SpeechSynthesisVoice[]>([]);
 const [voiceUri,setVoiceUri]=useState("");
 const [speechRate,setSpeechRate]=useState<CartoonRate>(.9);
 const localVoices=voicesForStoryLanguage(voices.filter(v=>v.localService===true),narrationLang);
 const voiceLabels=({ru:{voice:"Голос устройства",auto:"Автоматически",speed:"Скорость речи",note:"Локальный голос используется при просмотре. В экспорт не записывается."},uz:{voice:"Qurilma ovozi",auto:"Avtomatik",speed:"Nutq tezligi",note:"Mahalliy ovoz tomoşa vaqtida işlaydi. Eksportga yozilmaydi."},en:{voice:"Device voice",auto:"Automatic",speed:"Speech rate",note:"On-device voice is used for playback, not recorded in the export."}} as const)[lang];
 const [failed,setFailed]=useState(0);
 const [elapsed,setElapsed]=useState(0);
 const playback=useRef<{elapsed:number;started:number;paused:boolean}|null>(null);
 const lastFilm=useRef(id);
 const run=useRef(0);
 const timer=useRef<number|null>(null);
 const utterance=useRef<SpeechSynthesisUtterance|null>(null);
 const current=scenes[index];
 const cancel=()=>{
  ++run.current;
  const wasPaused=playback.current?.paused===true;
  playback.current=null;
  if(timer.current!==null){window.clearInterval(timer.current);timer.current=null;}
  if(utterance.current&&"speechSynthesis" in window){utterance.current.onend=null;utterance.current.onerror=null;window.speechSynthesis.cancel();if(wasPaused)window.speechSynthesis.resume();}
  utterance.current=null;
 };
 const reset=()=>{cancel();setPlaying(false);setEnded(false);setIndex(0);setElapsed(0);setFailed(0);setVoiceMissing(false);};
 useEffect(()=>{reset();return cancel;},[id,lang,personal]);
 useEffect(()=>{
  if(!("speechSynthesis" in window))return;
  const engine=window.speechSynthesis;
  const update=()=>setVoices(engine.getVoices().filter(v=>v.localService===true));
  update();engine.addEventListener("voiceschanged",update);
  return ()=>engine.removeEventListener("voiceschanged",update);
 },[]);
 useEffect(()=>{setVoiceUri("");},[narrationLang]);
 useEffect(()=>{if(id.startsWith("book:")&&!personal){reset();setId("three-pigs");}},[id,personal]);
 useEffect(()=>{setFailed(0);},[index]);
 useEffect(()=>{
  const hide=()=>{if(document.visibilityState==="hidden"){cancel();setPlaying(false);}};
  document.addEventListener("visibilitychange",hide);
  return ()=>{document.removeEventListener("visibilitychange",hide);cancel();};
 },[]);
 useEffect(()=>{
  if(!("caches" in window))return;
  let active=true;
  void listOfflineFilmIds().then(saved=>{
   if(!active)return;
   setDownloads(saved);
   if(canChooseInitialFilm.current&&!navigator.onLine&&!saved.has(lastFilm.current)){
    const first=filmedStories.find(story=>saved.has(story.id));
    if(first){
     lastFilm.current=first.id;
     setId(first.id);
    }
   }
   canChooseInitialFilm.current=false;
  }).catch(()=>{});
  return ()=>{active=false;};
 },[downloadRevision]);

 function selectView(next:"film"|"storyboard"){
  canChooseInitialFilm.current=false;
  if(next===view)return;
  cancel();
  setPlaying(false);
  if(next==="film"){
   if(hasClassicFilm(id))lastFilm.current=id;
   else setId(lastFilm.current);
  }
  setView(next);
 }
 function jump(next:number){
  cancel();setPlaying(false);setEnded(false);setIndex(Math.max(0,Math.min(scenes.length-1,next)));setElapsed(0);setFailed(0);
 }
 function start(at:number){
  cancel();
  const scene=scenes[at];
  if(!scene)return;
  setIndex(at);setFailed(0);setElapsed(0);setEnded(false);setPlaying(true);setVoiceMissing(false);
  const token=run.current;
  const clock={elapsed:0,started:performance.now(),paused:false};
  playback.current=clock;
  let narration=false;
  const advance=()=>{
   if(run.current!==token||clock.paused)return;
   const next=nextCartoonScene(at,scenes.length);
   if(next===null){cancel();setPlaying(false);setElapsed(scene.seconds);setEnded(true);}
   else start(next);
  };
  if(!muted&&"speechSynthesis" in window&&"SpeechSynthesisUtterance" in window){
   // Only a device-local matching voice. No cloud narration or user data upload.
   const engine=window.speechSynthesis;
   const voice=preferredStoryVoice(engine.getVoices().filter(v=>v.localService===true),narrationLang,voiceUri||null);
   if(voice){
    try{
     const speech=new SpeechSynthesisUtterance(scene.text);
     speech.lang=STORY_SPEECH_LOCALE[narrationLang];speech.voice=voice;speech.rate=speechRate;
     speech.onend=()=>{if(run.current===token)narration=false;};
     speech.onerror=()=>{if(run.current===token){narration=false;setVoiceMissing(true);}};
     utterance.current=speech;engine.speak(speech);narration=true;
    }catch{narration=false;setVoiceMissing(true);}
   }else setVoiceMissing(true);
  }else if(!muted)setVoiceMissing(true);
  timer.current=window.setInterval(()=>{
   if(run.current!==token||clock.paused)return;
   const seconds=(clock.elapsed+performance.now()-clock.started)/1000;
   setElapsed(Math.min(seconds,scene.seconds));
   // A bounded watchdog also handles missing Safari speech completion events.
   if(shouldAdvanceCartoon(seconds,scene.seconds,narration,speechRate))advance();
  },200);
 }
 function togglePlayback(){
  const clock=playback.current;
  if(playing&&clock){
   clock.elapsed+=Math.max(0,performance.now()-clock.started);
   clock.paused=true;
   if(utterance.current&&"speechSynthesis" in window)window.speechSynthesis.pause();
   setPlaying(false);
   return;
  }
  if(clock?.paused&&!ended){
   clock.started=performance.now();clock.paused=false;
   if(utterance.current&&"speechSynthesis" in window)window.speechSynthesis.resume();
   setPlaying(true);
   return;
  }
  start(ended?0:index);
 }
 const image=current?(failed===0&&current.animation?current.animation:failed<=(current.animation?1:0)?current.image:current.fallback||"/images/wondertale-hero.webp"):"";
 return <section className="cartoon-studio">
  <div className="cartoon-heading">
   <div><h1>{t.title}</h1><p>{t.intro}</p></div>
  </div>
  <div className="cartoon-view-switch" role="group" aria-label={modeLabels.label}>
   <button type="button" className="chip" aria-pressed={view==="film"} onClick={()=>selectView("film")}>{modeLabels.film}</button>
   <button type="button" className="chip" aria-pressed={view==="storyboard"} onClick={()=>selectView("storyboard")}>{modeLabels.storyboard}</button>
  </div>
  {view==="film"&&<>
   <div className="cartoon-catalog" role="group" aria-label={modeLabels.catalog}>
    {filmedStories.map(story=><button key={story.id} type="button" className="book-tile cartoon-tile" aria-pressed={id===story.id} aria-description={downloads.has(story.id)?downloadedLabel:undefined} onClick={()=>{canChooseInitialFilm.current=false;lastFilm.current=story.id;setId(story.id);}}>
     <img src={"/images/classics/"+story.id+"/pages/page-1.png"} width={48} height={50} alt=""/>
     <strong>{story.title[lang]}</strong>
     {downloads.has(story.id)&&<span className="cartoon-downloaded" title={downloadedLabel} aria-hidden="true"><Download size={10}/></span>}
     {id===story.id&&<Check size={15} aria-hidden="true"/>}
    </button>)}
   </div>
   <ClassicFilm key={id+":"+lang} storyId={id} title={selectedTitle} lang={lang} onStoryboard={()=>selectView("storyboard")} onDownloadsChanged={()=>setDownloadRevision(previous=>previous+1)}/>
  </>}
  {view==="storyboard"&&current&&<div className="form-card cartoon-player">
   <label className="cartoon-select">{t.choose}
    <select value={id} onChange={e=>{cancel();setPlaying(false);setIndex(0);setId(e.target.value);}}>
     <optgroup label={personalCopy[lang].classic}>{classics.map(story=><option key={story.id} value={story.id}>{story.title[lang]}</option>)}</optgroup>
     {localBooks.length>0&&<optgroup label={personalCopy[lang].personal}>{localBooks.filter(book=>book.pages.length>0).map(book=><option key={book.id} value={"book:"+book.id}>{book.title}</option>)}</optgroup>}
    </select>
   </label>
   <div className="cartoon-screen">
    <div className={"cartoon-picture"+(playing?" cartoon-moving":"")} key={id+":"+index}>
     <img src={image} alt={selectedTitle} onError={()=>setFailed(f=>Math.min(2+(current.animation?1:0),f+1))}/>
    </div>
    <span className="cartoon-scene-label">{t.scene} {index+1}/{scenes.length}</span>
    {ended&&<div className="cartoon-end">{t.finished}</div>}
   </div>
   <div className="cartoon-progress" role="progressbar" aria-label={t.scene} aria-valuenow={index+1} aria-valuemin={1} aria-valuemax={scenes.length}><span style={{width:((index+Math.min(1,elapsed/current.seconds))/scenes.length*100)+"%"}}/></div>
   <div className="cartoon-controls">
    <button type="button" className="icon-button" aria-label={t.previous} disabled={index===0} onClick={()=>jump(index-1)}><ChevronLeft size={21}/></button>
    <button type="button" className="primary-button cartoon-play" onClick={togglePlayback}>{playing?<Pause size={19}/>:<Play size={19}/>} {playing?t.pause:t.play}</button>
    <button type="button" className="icon-button" aria-label={t.nextScene} disabled={index>=scenes.length-1} onClick={()=>jump(index+1)}><ChevronRight size={21}/></button>
    <button type="button" className="icon-button" aria-label={muted?t.silent:t.voice} aria-pressed={!muted} onClick={()=>{cancel();setPlaying(false);setMuted(v=>!v);}}>{muted?<VolumeX size={20}/>:<Volume2 size={20}/>}</button>
    <button type="button" className="icon-button" aria-label={t.restart} onClick={reset}><RotateCcw size={19}/></button>
   </div>
   {!muted&&<div className="cartoon-voice-settings">
    <label className="cartoon-select">{voiceLabels.voice}<select value={localVoices.some(v=>v.voiceURI===voiceUri)?voiceUri:""} disabled={localVoices.length===0} onChange={e=>{cancel();setPlaying(false);setElapsed(0);setVoiceUri(e.target.value);}}><option value="">{voiceLabels.auto}</option>{localVoices.map(v=><option key={v.voiceURI} value={v.voiceURI}>{v.name}</option>)}</select></label>
    <label className="cartoon-select">{voiceLabels.speed}<select value={speechRate} onChange={e=>{cancel();setPlaying(false);setElapsed(0);setSpeechRate(validCartoonRate(Number(e.target.value)));}}>{CARTOON_RATES.map(rate=><option key={rate} value={rate}>{rate}×</option>)}</select></label>
    <p className="cartoon-notice">{voiceLabels.note}</p>
   </div>}
   {(voiceMissing||localVoices.length===0)&&!muted&&<p className="cartoon-notice" role="status">{t.noVoice}</p>}
   <p className="cartoon-caption" aria-live="polite">{current.text}</p>
   <div className="cartoon-strip" role="group" aria-label={t.scene}>{scenes.map((scene,i)=><button key={scene.number} type="button" className="icon-button" aria-label={t.scene+" "+scene.number} aria-current={i===index?"step":undefined} onClick={()=>jump(i)}>{scene.number}</button>)}</div>
   <p className="cartoon-notice">{personal?personalCopy[lang].note:t.note}</p>
   <StoryboardVideoExport key={id+":"+lang+":"+JSON.stringify(scenes.map(scene=>[scene.number,scene.text,scene.image]))} scenes={scenes} lang={lang} films={sessionFilms} onSaveFilm={blob=>{
    const item={id:String(++filmSequence.current),title:selectedTitle,blob};
    setSessionFilms(previous=>addSessionMontage(previous,item));
   }} onStart={()=>{cancel();setPlaying(false);}}/>
   {!localBooks.length&&<p className="cartoon-notice">{personalCopy[lang].empty}</p>}
  </div>}
  {sessionFilms.length>0&&<SessionMontageLibrary films={sessionFilms} lang={lang}
   onPlay={()=>{cancel();setPlaying(false);}}
   onRemove={filmId=>setSessionFilms(previous=>previous.filter(film=>film.id!==filmId))}/>}
 </section>;
}
