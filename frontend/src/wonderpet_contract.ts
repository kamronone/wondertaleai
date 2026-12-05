export const actions=["feed","pet","play"] as const;
export const accessories=["none","scarf","crown","star"] as const;
export type Action=typeof actions[number];
export type Accessory=typeof accessories[number];
export type Pet={xp:number;level:number;counts:Record<Action,number>;accessory:Accessory;accessories:{id:Accessory;required_xp:number;unlocked:boolean}[]};
export function parsePet(input:unknown):Pet|null{
 if(!input||typeof input!=="object")return null;
 const p=input as Pet;
 if(!Number.isInteger(p.xp)||p.xp<0||p.xp>15||p.level!==1+Math.floor(p.xp/5)||!p.counts||!accessories.includes(p.accessory)||!Array.isArray(p.accessories)||p.accessories.length!==4)return null;
 if(!actions.every(a=>Number.isInteger(p.counts[a])&&p.counts[a]>=0&&p.counts[a]<=5)||actions.reduce((s,a)=>s+p.counts[a],0)!==p.xp)return null;
 if(!accessories.every((a,i)=>p.accessories.some(x=>x?.id===a&&x.required_xp===i*5&&x.unlocked===(p.xp>=i*5))))return null;
 return p.accessories.some(x=>x.id===p.accessory&&x.unlocked)?p:null;
}
