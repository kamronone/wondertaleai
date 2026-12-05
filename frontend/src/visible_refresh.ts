import {useEffect,useRef} from "react";
/** Read-only refreshes only for the visible module and foreground document.
 * Preserve in-flight mutations: callers own cancellation on unmount/session change. */
export function useVisibleRefresh(visible:boolean,refresh:()=>void,events:readonly string[]=[],revision:unknown=null){
 const latest=useRef(refresh);latest.current=refresh;
 const eventKey=events.join("|");
 useEffect(()=>{
  if(!visible)return;
  let timer:ReturnType<typeof setTimeout>|undefined;
  let last=0;
  function schedule(force=false){
   if(document.visibilityState!=="visible"||!navigator.onLine)return;
   if(timer!==undefined)clearTimeout(timer);
   const delay=force?100:Math.max(100,1500-(Date.now()-last));
   timer=setTimeout(()=>{
    timer=undefined;
    if(document.visibilityState!=="visible"||!navigator.onLine)return;
    last=Date.now();latest.current();
   },delay);
  }
  const focus=()=>schedule();
  const changed=()=>schedule(true);
  const names=eventKey?eventKey.split("|"):[];
  schedule(true);
  window.addEventListener("focus",focus);
  window.addEventListener("online",changed);
  document.addEventListener("visibilitychange",focus);
  names.forEach(name=>window.addEventListener(name,changed));
  return()=>{
   if(timer!==undefined)clearTimeout(timer);
   window.removeEventListener("focus",focus);
   window.removeEventListener("online",changed);
   document.removeEventListener("visibilitychange",focus);
   names.forEach(name=>window.removeEventListener(name,changed));
  };
 },[visible,eventKey,revision]);
}
