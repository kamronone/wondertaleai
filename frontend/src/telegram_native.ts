import {useEffect,useRef,useState} from "react";
import {supported,safeCall,bindNativeButton,applyNativeColors,shareUrl,type TelegramNative} from "./telegram_native_contract";
export function nativeApp():TelegramNative|null{
 if(import.meta.env.VITE_ENABLE_TELEGRAM!=="true"||import.meta.env.VITE_ENABLE_TELEGRAM_NATIVE!=="true")return null;
 const app=(window as Window&{Telegram?:{WebApp?:TelegramNative}}).Telegram?.WebApp;
 return app?.initData?app:null;
}
export function nativeFeedback(kind:"selection"|"success"|"light"){
 const app=nativeApp();if(!supported(app,"6.1"))return;
 // Respect reduced motion preference and don't use feedback for errors or reminders.
 if(window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
 safeCall(()=>{if(kind==="selection")app?.HapticFeedback?.selectionChanged();else if(kind==="success")app?.HapticFeedback?.notificationOccurred("success");else app?.HapticFeedback?.impactOccurred("light");});
}
export function shareInvitation(link:string,text:string):boolean{
 const url=shareUrl(link,text);if(!url)return false;
 const app=nativeApp();
 if(app?.openTelegramLink&&safeCall(()=>app.openTelegramLink!(url)))return true;
 // Preserve original Telegram in-app sharing even with native enhancement disabled.
 const existing=(window as Window&{Telegram?:{WebApp?:TelegramNative}}).Telegram?.WebApp;
 if(import.meta.env.VITE_ENABLE_TELEGRAM==="true"&&existing?.initData&&existing.openTelegramLink&&safeCall(()=>existing.openTelegramLink!(url)))return true;
 return safeCall(()=>{window.open(url,"_blank","noopener,noreferrer");});
}
export function useTelegramNative({back,showBack,settings,showSettings,theme}:{back:()=>void;showBack:boolean;settings:()=>void;showSettings:boolean;theme:string}){
 const latest=useRef({back,settings});latest.current={back,settings};
 const [revision,setRevision]=useState(0),[fullscreen,setFullscreen]=useState(false),[fullscreenFailed,setFullscreenFailed]=useState(false);
 useEffect(()=>{
  const ready=()=>setRevision(v=>v+1);
  window.addEventListener("wondertale:telegram-ready",ready);
  return()=>window.removeEventListener("wondertale:telegram-ready",ready);
 },[]);
 useEffect(()=>{
  const app=nativeApp();
  if(!app)return;
  const disposeBack=supported(app,"6.1")?bindNativeButton(app.BackButton,showBack,()=>latest.current.back()):()=>{};
  const disposeSettings=supported(app,"7.0")?bindNativeButton(app.SettingsButton,showSettings,()=>latest.current.settings()):()=>{};
  return()=>{disposeBack();disposeSettings();};
 },[showBack,showSettings,revision]);
 useEffect(()=>{
  const app=nativeApp();if(!app)return;
  const sync=()=>applyNativeColors(app,theme);
  sync();safeCall(()=>app.onEvent?.("themeChanged",sync));
  return()=>{safeCall(()=>app.offEvent?.("themeChanged",sync));};
 },[theme,revision]);
 useEffect(()=>{
  const app=nativeApp();if(!app||!supported(app,"8.0"))return;
  const changed=()=>{setFullscreen(Boolean(app.isFullscreen));setFullscreenFailed(false);};
  const failed=()=>setFullscreenFailed(true);
  changed();safeCall(()=>app.onEvent?.("fullscreenChanged",changed));safeCall(()=>app.onEvent?.("fullscreenFailed",failed));
  return()=>{safeCall(()=>app.offEvent?.("fullscreenChanged",changed));safeCall(()=>app.offEvent?.("fullscreenFailed",failed));};
 },[revision]);
 const app=nativeApp();
 const available=supported(app,"8.0")&&typeof app?.requestFullscreen==="function"&&typeof app?.exitFullscreen==="function";
 const toggle=()=>{if(!available||!app)return;setFullscreenFailed(false);if(!safeCall(()=>{if(app.isFullscreen)app.exitFullscreen!();else app.requestFullscreen!();}))setFullscreenFailed(true);};
 return {available,fullscreen,fullscreenFailed,toggle};
}
