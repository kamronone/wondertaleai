import {catalogIds,type CatalogId,type Question} from "./friend_quest_contract";
export type Task={day:number;catalog_id:CatalogId;title:string;questions:Question[];best:number;completed:boolean;attempts_remaining:number;badges:{id:CatalogId;title:string;earned:boolean}[]};
export function parseTask(value:unknown):Task|null{
 if(!value||typeof value!=="object")return null;
 const v=value as Task;
 if(!Number.isSafeInteger(v.day)||v.day<1||!catalogIds.includes(v.catalog_id)||typeof v.title!=="string"||
 !Number.isInteger(v.best)||v.best<0||v.best>3||v.completed!==(v.best>=2)||!Number.isInteger(v.attempts_remaining)||v.attempts_remaining<0||v.attempts_remaining>3)return null;
 if(!Array.isArray(v.questions)||v.questions.length!==3||new Set(v.questions.map(q=>q?.id)).size!==3||
 !v.questions.every(q=>q&&Number.isInteger(q.id)&&q.id>=1&&q.id<=10&&typeof q.text==="string"&&Array.isArray(q.options)&&q.options.length===3&&q.options.every(a=>typeof a==="string")))return null;
 if(!Array.isArray(v.badges)||v.badges.length!==4||!catalogIds.every(id=>v.badges.some(b=>b&&b.id===id&&typeof b.title==="string"&&typeof b.earned==="boolean")))return null;
 return v;
}
export function parseTaskResult(value:unknown):{score:number;task:Task}|null{
 if(!value||typeof value!=="object")return null;
 const v=value as {score:number;task:unknown};
 const task=parseTask(v.task);
 return task&&Number.isInteger(v.score)&&v.score>=0&&v.score<=3&&task.best>=v.score?{score:v.score,task}:null;
}
