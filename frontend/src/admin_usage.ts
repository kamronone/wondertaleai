type Quota={used:number;configured_cap:number};
export type AdminUsage={day_utc:string;stories:Quota;text_attempts:Quota;illustrations:Quota;photo_budget:{reserved_micro_usd:number;configured_cap_micro_usd:number};image_charge_reviews:{total:number;charged:number;not_charged:number;unknown:number;unreviewed_terminal:number;confirmed_micro_usd:number}};
function obj(v:unknown):Record<string,unknown>{if(!v||typeof v!=="object"||Array.isArray(v))throw Error("Invalid usage");return v as Record<string,unknown>;}
function n(v:unknown):number{if(typeof v!=="number"||!Number.isSafeInteger(v)||v<0)throw Error("Invalid usage count");return v;}
function quota(v:unknown):Quota{const r=obj(v);return {used:n(r.used),configured_cap:n(r.configured_cap)};}
export function parseAdminUsage(v:unknown):AdminUsage{
 const r=obj(v),p=obj(r.photo_budget),c=obj(r.image_charge_reviews);
 if(r.mode!=="preview"||r.currency!=="USD"||r.unit!=="micro_usd"||r.provider_total_micro_usd!==null||c.scope!=="retained_records_all_time"||typeof r.day_utc!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(r.day_utc))throw Error("Invalid usage scope");
 const reviews={total:n(c.total),charged:n(c.charged),not_charged:n(c.not_charged),unknown:n(c.unknown),unreviewed_terminal:n(c.unreviewed_terminal),confirmed_micro_usd:n(c.confirmed_micro_usd)};
 if(reviews.total!==reviews.charged+reviews.not_charged+reviews.unknown)throw Error("Invalid review totals");
 return {day_utc:r.day_utc,stories:quota(r.stories),text_attempts:quota(r.text_attempts),illustrations:quota(r.illustrations),photo_budget:{reserved_micro_usd:n(p.reserved_micro_usd),configured_cap_micro_usd:n(p.configured_cap_micro_usd)},image_charge_reviews:reviews};
}
