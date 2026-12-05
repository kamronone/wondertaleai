/** Validate the complete parent-owned profile list before allowing writes. */
export type Child={id:string;nickname:string;age:number;created_at:string};
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
export function parseFamilyProfiles(value:unknown):Child[]{
 if(!Array.isArray(value)||value.length>5)throw Error("Invalid child profiles");
 const seen=new Set<string>();
 return value.map(item=>{
  if(!item||typeof item!=="object"||Array.isArray(item))throw Error("Invalid child profile");
  const row=item as Record<string,unknown>;
  if(typeof row.id!=="string"||!uuid.test(row.id)||seen.has(row.id)||
     typeof row.nickname!=="string"||!row.nickname.trim()||row.nickname.length>45||
     typeof row.age!=="number"||!Number.isInteger(row.age)||row.age<2||row.age>14||
     typeof row.created_at!=="string"||!row.created_at.trim()||row.created_at.length>80)
   throw Error("Invalid child profile");
  seen.add(row.id);
  return {id:row.id,nickname:row.nickname,age:row.age,created_at:row.created_at};
 });
}
