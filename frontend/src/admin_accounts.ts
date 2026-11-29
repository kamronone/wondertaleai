const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export type AdminAccount={id:string;created_at:string;verified:boolean;protected:boolean};
export type AccountPage={items:AdminAccount[];next_cursor:string|null};
function obj(value:unknown):Record<string,unknown>{
 if(!value||typeof value!=="object"||Array.isArray(value))throw Error("Invalid account response");
 return value as Record<string,unknown>;
}
export function parseAccountPage(value:unknown,after:string|null):AccountPage{
 const v=obj(value);
 if(!Array.isArray(v.items)||v.items.length>20)throw Error("Invalid account list");
 let last=after??"";
 const items=v.items.map((item:unknown):AdminAccount=>{
  const r=obj(item);
  if(typeof r.id!=="string"||!uuid.test(r.id)||r.id<=last||typeof r.created_at!=="string"||!Number.isFinite(Date.parse(r.created_at))||typeof r.verified!=="boolean"||typeof r.protected!=="boolean")throw Error("Invalid account");
  last=r.id;
  return {id:r.id,created_at:r.created_at,verified:r.verified,protected:r.protected};
 });
 if(v.next_cursor!==null&&(items.length!==20||v.next_cursor!==last))throw Error("Invalid cursor");
 return {items,next_cursor:v.next_cursor as string|null};
}
export function parseRevocation(value:unknown):number{
 const r=obj(value);
 if(r.account_blocked!==false||typeof r.revoked_sessions!=="number"||!Number.isSafeInteger(r.revoked_sessions)||r.revoked_sessions<0)throw Error("Invalid revocation");
 return r.revoked_sessions;
}
