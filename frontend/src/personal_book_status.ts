export const pageStates=["not_requested","pending_review","needs_review","ready"] as const;
export type PageState=typeof pageStates[number];
export type BookReadiness={total_pages:number;counts:Record<PageState,number>;pages:{page_number:number;status:PageState}[]};
function obj(v:unknown):Record<string,unknown>{if(!v||typeof v!=="object"||Array.isArray(v))throw Error("Invalid progress");return v as Record<string,unknown>;}
export function parseBookReadiness(value:unknown):BookReadiness{
 const v=obj(value),c=obj(v.counts);
 if(v.generation_started!==false||typeof v.total_pages!=="number"||![8,12,20].includes(v.total_pages)||!Array.isArray(v.pages)||v.pages.length!==v.total_pages)throw Error("Invalid progress");
 const counts={not_requested:0,pending_review:0,needs_review:0,ready:0};
 const pages=v.pages.map((item:unknown,i:number)=>{
  const r=obj(item);
  if(r.page_number!==i+1||!pageStates.includes(r.status as PageState))throw Error("Invalid page");
  const status=r.status as PageState;counts[status]++;
  return {page_number:i+1,status};
 });
 if(pageStates.some(s=>c[s]!==counts[s]))throw Error("Invalid counts");
 return {total_pages:v.total_pages,counts,pages};
}
