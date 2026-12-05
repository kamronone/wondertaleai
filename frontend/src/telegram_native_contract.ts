/** Defensive Telegram bridge. UI convenience only, never identity or permissions. */
export type TelegramNative={
 initData?:string;isVersionAtLeast?:(version:string)=>boolean;
 BackButton?:{show:()=>void;hide:()=>void;onClick:(fn:()=>void)=>void;offClick:(fn:()=>void)=>void};
 SettingsButton?:{show:()=>void;hide:()=>void;onClick:(fn:()=>void)=>void;offClick:(fn:()=>void)=>void};
 HapticFeedback?:{selectionChanged:()=>void;notificationOccurred:(kind:"success"|"warning"|"error")=>void;impactOccurred:(style:"light")=>void};
 requestFullscreen?:()=>void;exitFullscreen?:()=>void;isFullscreen?:boolean;
 setHeaderColor?:(color:string)=>void;setBackgroundColor?:(color:string)=>void;setBottomBarColor?:(color:string)=>void;
 openTelegramLink?:(url:string)=>void;
 onEvent?:(name:string,fn:()=>void)=>void;offEvent?:(name:string,fn:()=>void)=>void;
};
export function supported(app:TelegramNative|null,version:string):boolean{
 try{return Boolean(app?.initData&&app.isVersionAtLeast?.(version));}catch{return false;}
}
export function safeCall(fn:()=>void):boolean{
 try{fn();return true;}catch{return false;}
}
export function shareUrl(link:string,text:string):string|null{
 try{
  const u=new URL(link);
  if(u.origin!=="https://t.me"||u.username||u.password||u.hash||!/^\/[A-Za-z][A-Za-z0-9_]{4,31}$/.test(u.pathname)||!/^startapp=[qg]_[A-Za-z0-9_-]{32}$/.test(u.search.slice(1)))return null;
  return "https://t.me/share/url?url="+encodeURIComponent(u.href)+"&text="+encodeURIComponent(text.slice(0,200));
 }catch{return null;}
}
export function bindNativeButton(button:TelegramNative["BackButton"],visible:boolean,fn:()=>void):()=>void{
 if(!button)return()=>{};
 if(!visible){safeCall(()=>button.hide());return()=>{};}
 const registered=safeCall(()=>button.onClick(fn));
 if(registered)safeCall(()=>button.show());
 return()=>{if(registered)safeCall(()=>button.offClick(fn));safeCall(()=>button.hide());};
}
export function applyNativeColors(app:TelegramNative|null,theme:string){
 if(!app||!supported(app,"6.1"))return;
 const bg=theme==="night"?"#211c32":theme==="forest"?"#eaf5e8":"#fffbff";
 // Earlier clients accept theme keywords for header rather than arbitrary colors.
 safeCall(()=>app.setHeaderColor?.(supported(app,"6.9")?bg:"bg_color"));
 safeCall(()=>app.setBackgroundColor?.(bg));
 if(supported(app,"7.10"))safeCall(()=>app.setBottomBarColor?.(bg));
}
