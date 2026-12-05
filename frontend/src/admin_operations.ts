export type OpsStatus={checked_at:string;text_enabled_in_config:boolean;image_worker_enabled_in_config:boolean;illustrations_paused:boolean|null};
export type OpsEvent={id:string;actor_id:string|null;target_id:string|null;affected:number;created_at:string};
export type OpsPage={available:boolean;items:OpsEvent[];next_cursor:string|null};
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
function obj(v:unknown):Record<string,unknown>{if(!v||typeof v!=="object"||Array.isArray(v))throw Error("Invalid operations");return v as Record<string,unknown>;}
function date(v:unknown):string{if(typeof v!=="string"||!Number.isFinite(Date.parse(v)))throw Error("Invalid date");return v;}
function owner(v:unknown):string|null{if(v===null)return null;if(typeof v!=="string"||!uuid.test(v))throw Error("Invalid owner");return v;}
function seq(v:unknown):string{if(typeof v!=="string"||! /^[1-9][0-9]{0,18}$/.test(v)||v.length===19&&v>"9223372036854775807")throw Error("Invalid sequence");return v;}
function less(a:string,b:string):boolean{return a.length<b.length||a.length===b.length&&a<b;}
export function parseOpsStatus(v:unknown):OpsStatus{
 const r=obj(v);
 if(r.mode!=="preview"||r.api!=="reachable"||r.database!=="reachable"||r.worker_health!=="unknown"||r.provider_health!=="unknown"||typeof r.text_enabled_in_config!=="boolean"||typeof r.image_worker_enabled_in_config!=="boolean"||r.illustrations_paused!==null&&typeof r.illustrations_paused!=="boolean")throw Error("Invalid diagnostics");
 return {checked_at:date(r.checked_at),text_enabled_in_config:r.text_enabled_in_config,image_worker_enabled_in_config:r.image_worker_enabled_in_config,illustrations_paused:r.illustrations_paused};
}
export function parseOpsPage(v:unknown,before:string|null):OpsPage{
 const r=obj(v);
 if(typeof r.available!=="boolean"||!Array.isArray(r.items)||r.items.length>20)throw Error("Invalid event page");
 let last=before;
 const items=r.items.map((value:unknown):OpsEvent=>{
  const e=obj(value),id=seq(e.id);
  if(last!==null&&!less(id,last)||e.action!=="revoke_sessions"||typeof e.affected!=="number"||!Number.isSafeInteger(e.affected)||e.affected<=0)throw Error("Invalid event");
  last=id;return {id,actor_id:owner(e.actor_id),target_id:owner(e.target_id),affected:e.affected,created_at:date(e.created_at)};
 });
 if(!r.available&&(items.length!==0||r.next_cursor!==null)||r.next_cursor!==null&&(items.length!==20||r.next_cursor!==last))throw Error("Invalid event cursor");
 return {available:r.available,items,next_cursor:r.next_cursor as string|null};
}
