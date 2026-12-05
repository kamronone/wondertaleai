export const catalogIds=["three-pigs-v1","red-hood-v1","cinderella-v1","kolobok-v1"] as const;
export type CatalogId=typeof catalogIds[number];
export type CatalogItem={id:CatalogId;title:string;question_count:10};
export function isCatalogId(id:unknown):id is CatalogId{return typeof id==="string"&&catalogIds.some(x=>x===id);}
export function parseCatalog(value:unknown):CatalogItem[]{
 if(!Array.isArray(value))throw Error("Invalid catalog");
 const ids=new Set<string>();
 return value.filter((v):v is CatalogItem=>{
  if(!v||!isCatalogId(v.id)||typeof v.title!=="string"||v.question_count!==10||ids.has(v.id))return false;
  ids.add(v.id);return true;
 });
}
export type Question={id:number;text:string;options:string[]};
export type Quest={title:string;questions:Question[];attempts_remaining:number};
export type Invitation={code:string;catalog_id:CatalogId;expires_at:number;attempt_count:number;share_url:string};
export type QuestResult={score:number;total:10;stars:number;treasure_unlocked:boolean;attempts_remaining:number};
export function questCode(value:unknown):string|null{
 return typeof value==="string"&&/^[A-Za-z0-9_-]{32}$/.test(value)?value:null;
}
export function launchQuestCode(raw:string):string|null{
 // Routing hint only; server authenticates all access independently.
 const start=new URLSearchParams(raw).get("start_param");
 return start?.startsWith("q_")?questCode(start.slice(2)):null;
}
export function shareLink(value:unknown,code:string):string|null{
 if(typeof value!=="string"||!questCode(code))return null;
 try{
  const u=new URL(value);
  if(u.origin!=="https://t.me"||u.username||u.password||u.hash||
     !/^\/[A-Za-z][A-Za-z0-9_]{4,31}$/.test(u.pathname)||
     u.searchParams.get("startapp")!=="q_"+code||[...u.searchParams].length!==1)return null;
  return u.href;
 }catch{return null;}
}
export function parseQuest(value:unknown):Quest|null{
 if(!value||typeof value!=="object")return null;
 const q=value as Quest;
 if(typeof q.title!=="string"||!Array.isArray(q.questions)||q.questions.length!==10||
    !Number.isInteger(q.attempts_remaining)||q.attempts_remaining<0||q.attempts_remaining>5)return null;
 if(!q.questions.every((v,i)=>v&&v.id===i+1&&typeof v.text==="string"&&Array.isArray(v.options)&&v.options.length===3&&v.options.every(a=>typeof a==="string")))return null;
 return q;
}
export function parseResult(value:unknown):QuestResult|null{
 if(!value||typeof value!=="object")return null;
 const r=value as QuestResult;
 return Number.isInteger(r.score)&&r.score>=0&&r.score<=10&&r.total===10&&r.stars===r.score&&
 r.treasure_unlocked===(r.score===10)&&Number.isInteger(r.attempts_remaining)&&r.attempts_remaining>=0&&r.attempts_remaining<=5?r:null;
}
export function parseInvites(value:unknown):Invitation[]{
 if(!Array.isArray(value))throw Error("Invalid invites");
 return value.filter((x):x is Invitation=>Boolean(x&&questCode(x.code)&&isCatalogId(x.catalog_id)&&
 Number.isInteger(x.expires_at)&&Number.isInteger(x.attempt_count)&&x.attempt_count>=0&&shareLink(x.share_url,x.code)));
}
