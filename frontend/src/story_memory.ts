/** Offline memory game. Fixed public artwork, no user media. */
export const MEMORY_ART=["three-pigs","red-hood","cinderella","rapunzel"] as const;
export type MemoryArt=typeof MEMORY_ART[number];
export type PairCount=2|3|4;
export type MemoryCard={id:number;art:MemoryArt};
export type MemoryState={cards:MemoryCard[];open:number[];matched:number[];moves:number};
export function createMemory(count:PairCount,random:()=>number=Math.random):MemoryState{
 if(![2,3,4].includes(count))throw Error("Invalid pair count");
 const cards=MEMORY_ART.slice(0,count).flatMap((art,i)=>[{id:i*2,art},{id:i*2+1,art}]);
 for(let i=cards.length-1;i>0;i--){
  const n=random();
  if(!Number.isFinite(n)||n<0||n>=1)throw Error("Invalid random value");
  const j=Math.floor(n*(i+1));
  [cards[i],cards[j]]=[cards[j],cards[i]];
 }
 return {cards,open:[],matched:[],moves:0};
}
export function revealMemory(state:MemoryState,id:number):MemoryState{
 if(state.open.length>=2||state.open.includes(id)||state.matched.includes(id))return state;
 const card=state.cards.find(c=>c.id===id);
 if(!card)return state;
 if(!state.open.length)return {...state,open:[id]};
 const first=state.cards.find(c=>c.id===state.open[0]);
 if(!first)return state;
 if(first.art===card.art)return {...state,open:[],matched:[...state.matched,first.id,id],moves:state.moves+1};
 return {...state,open:[first.id,id],moves:state.moves+1};
}
export function hideMemory(state:MemoryState):MemoryState{
 return state.open.length===2?{...state,open:[]}:state;
}
