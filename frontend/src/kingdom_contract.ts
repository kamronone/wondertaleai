export const itemIds=["garden","fountain","dragon"] as const;
export type ItemId=typeof itemIds[number];
export type Kingdom={earned:number;balance:number;items:{id:ItemId;cost:number;unlocked:boolean}[]};
export function parseKingdom(value:unknown):Kingdom|null{
 if(!value||typeof value!=="object")return null;
 const v=value as Kingdom;
 if(!Number.isSafeInteger(v.earned)||v.earned<0||!Number.isSafeInteger(v.balance)||v.balance<0||v.balance>v.earned||!Array.isArray(v.items)||v.items.length!==3)return null;
 const prices={garden:2,fountain:3,dragon:5};
 const ids=new Set<string>();
 for(const i of v.items){
  if(!i||!itemIds.includes(i.id)||ids.has(i.id)||i.cost!==prices[i.id]||typeof i.unlocked!=="boolean")return null;
  ids.add(i.id);
 }
 if(v.earned-v.balance!==v.items.reduce((sum,i)=>sum+(i.unlocked?i.cost:0),0))return null;
 return v;
}
