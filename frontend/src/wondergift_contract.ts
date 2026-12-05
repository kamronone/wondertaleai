export const giftKinds=["dragon","castle","star"] as const;
export type GiftKind=typeof giftKinds[number];
export type Gift={code:string;kind:GiftKind;expires_at:number;received:boolean;share_url:string|null};
export function giftCode(raw:string):string|null{
 const v=new URLSearchParams(raw).get("start_param");
 return v&&/^g_[A-Za-z0-9_-]{32}$/.test(v)?v.slice(2):null;
}
export function safeGiftLink(raw:unknown,code:string):string|null{
 if(typeof raw!=="string"||!/^[A-Za-z0-9_-]{32}$/.test(code))return null;
 try{
  const u=new URL(raw);
  return u.origin==="https://t.me"&&!u.username&&!u.password&&!u.hash&&/^\/[A-Za-z][A-Za-z0-9_]{4,31}$/.test(u.pathname)&&u.searchParams.get("startapp")==="g_"+code&&u.searchParams.toString()==="startapp=g_"+code?u.href:null;
 }catch{return null;}
}
export function parseGift(v:unknown):Gift|null{
 if(!v||typeof v!=="object")return null;
 const g=v as Gift;
 return typeof g.code==="string"&&/^[A-Za-z0-9_-]{32}$/.test(g.code)&&giftKinds.includes(g.kind)&&Number.isSafeInteger(g.expires_at)&&typeof g.received==="boolean"&&(g.received?g.share_url===null:!!safeGiftLink(g.share_url,g.code))?g:null;
}
