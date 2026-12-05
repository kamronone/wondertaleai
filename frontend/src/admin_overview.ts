const fields=["total","queued","processing","completed","needs_review","other"] as const;
type Jobs=Record<typeof fields[number],number>;
export type AdminOverview={mode:"preview";scope:"current_database";accounts:{total:number;verified:number};books:{total:number};jobs:{text:Jobs;illustrations:Jobs}};
const record=(value:unknown):Record<string,unknown>=>{
 if(typeof value!=="object"||value===null||Array.isArray(value))throw Error("Invalid overview");
 return value as Record<string,unknown>;
};
const count=(value:unknown):number=>{
 if(typeof value!=="number"||!Number.isSafeInteger(value)||value<0)throw Error("Invalid count");
 return value;
};
function jobs(value:unknown):Jobs{
 const v=record(value);
 const j={total:count(v.total),queued:count(v.queued),processing:count(v.processing),completed:count(v.completed),needs_review:count(v.needs_review),other:count(v.other)};
 if(j.total!==j.queued+j.processing+j.completed+j.needs_review+j.other)throw Error("Invalid job totals");
 return j;
}
export function parseAdminOverview(value:unknown):AdminOverview{
 const v=record(value),a=record(v.accounts),b=record(v.books),j=record(v.jobs);
 if(v.mode!=="preview"||v.scope!=="current_database")throw Error("Invalid overview scope");
 const accounts={total:count(a.total),verified:count(a.verified)};
 if(accounts.verified>accounts.total)throw Error("Invalid account totals");
 return {mode:"preview",scope:"current_database",accounts,books:{total:count(b.total)},jobs:{text:jobs(j.text),illustrations:jobs(j.illustrations)}};
}
