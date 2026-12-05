export type ReviewKind="text"|"illustrations";
export type ReviewJob={id:string;created_at:string;completed_at:string|null;status:"needs_review"};
export type ReviewPage={items:ReviewJob[];next_cursor:string|null};
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
function record(v:unknown):Record<string,unknown>{
 if(!v||typeof v!=="object"||Array.isArray(v))throw Error("Invalid review response");
 return v as Record<string,unknown>;
}
function date(v:unknown):string{
 if(typeof v!=="string"||!Number.isFinite(Date.parse(v)))throw Error("Invalid date");
 return v;
}
export function parseReviewPage(value:unknown,kind:ReviewKind,after:string|null):ReviewPage{
 const v=record(value);
 if(v.kind!==kind||v.scope!=="operational_review"||v.approval_enabled!==false||!Array.isArray(v.items)||v.items.length>20)throw Error("Invalid review scope");
 let last=after??"";
 const items=v.items.map((item:unknown):ReviewJob=>{
  const r=record(item);
  if(typeof r.id!=="string"||!uuid.test(r.id)||r.id<=last||r.status!=="needs_review")throw Error("Invalid review item");
  last=r.id;
  return {id:r.id,created_at:date(r.created_at),completed_at:r.completed_at===null?null:date(r.completed_at),status:"needs_review"};
 });
 if(v.next_cursor!==null&&(items.length!==20||v.next_cursor!==last))throw Error("Invalid cursor");
 return {items,next_cursor:v.next_cursor as string|null};
}
