export type CartoonReview={id:string;book_id:string;style:"storybook"|"watercolor"|"pencil";clip_seconds:4|6|8;scene_count:number;duration_seconds:number;status:"pending_review"|"cancelled";reserved_micro_usd:number|null;estimated_micro_usd:number|null;estimate_limit_micro_usd:number|null;estimate_state:"unconfigured"|"within_limit"|"exceeds_limit"};
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
function record(value:unknown):Record<string,unknown>{if(!value||typeof value!=="object"||Array.isArray(value))throw Error("Invalid review");return value as Record<string,unknown>;}
function money(v:unknown):number|null{if(v===null)return null;if(typeof v!=="number"||!Number.isSafeInteger(v)||v<0)throw Error("Invalid estimate");return v;}
export function parseCartoonReview(value:unknown):CartoonReview{
 const r=record(value),estimate=money(r.estimated_micro_usd),limit=money(r.estimate_limit_micro_usd),reserved=money(r.reserved_micro_usd);
 const state=estimate===null||limit===null?"unconfigured":estimate<=limit?"within_limit":"exceeds_limit";
 if(typeof r.id!=="string"||!uuid.test(r.id)||typeof r.book_id!=="string"||!uuid.test(r.book_id)||!["storybook","watercolor","pencil"].includes(r.style as string)||![4,6,8].includes(r.clip_seconds as number)||![8,12,20].includes(r.scene_count as number)||r.duration_seconds!==Number(r.clip_seconds)*Number(r.scene_count)||!["pending_review","cancelled"].includes(r.status as string)||r.generation_started!==false||r.budget_reserved!==(reserved!==null)||reserved===0||r.video_available!==false||r.estimate_state!==state)throw Error("Invalid review metadata");
 return {id:r.id,book_id:r.book_id,style:r.style as CartoonReview["style"],clip_seconds:r.clip_seconds as CartoonReview["clip_seconds"],scene_count:r.scene_count as number,duration_seconds:r.duration_seconds as number,status:r.status as CartoonReview["status"],reserved_micro_usd:reserved,estimated_micro_usd:estimate,estimate_limit_micro_usd:limit,estimate_state:state};
}
export function parseCartoonReviews(value:unknown):CartoonReview[]{
 if(!Array.isArray(value)||value.length>20)throw Error("Invalid queue");
 const rows=value.map(parseCartoonReview);
 if(new Set(rows.map(r=>r.id)).size!==rows.length)throw Error("Duplicate review");
 return rows;
}
