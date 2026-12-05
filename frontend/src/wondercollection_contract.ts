export const cardIds=["fox","knight","princess","dragon","fairy","unicorn"] as const;
export type CardId=typeof cardIds[number];
const thresholds=[1,5,10,1,1,15] as const;
export type Collection={cards:{id:CardId;progress:number;required:number;unlocked:boolean}[];unlocked:number;total:number};
export function parseCollection(value:unknown):Collection|null{
 if(!value||typeof value!=="object")return null;
 const data=value as Collection;
 if(data.total!==cardIds.length||!Array.isArray(data.cards)||data.cards.length!==cardIds.length)return null;
 if(!data.cards.every((card,i)=>card&&card.id===cardIds[i]&&card.required===thresholds[i]&&Number.isInteger(card.progress)&&card.progress>=0&&card.progress<=card.required&&card.unlocked===(card.progress>=card.required)))return null;
 return data.unlocked===data.cards.filter(c=>c.unlocked).length?data:null;
}
