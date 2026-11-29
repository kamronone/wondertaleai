/** Session-only mastery badges. No persistence, scoring or account identifiers. */
export const GAME_IDS=["word","order","memory","puzzle","hero"] as const;
export type GameId=typeof GAME_IDS[number];
export function availableGames(wordCount:number,orderCount:number):GameId[]{
 return GAME_IDS.filter(id=>id==="word"?wordCount>0:id==="order"?orderCount>0:true);
}
export function recordCompletion(previous:readonly GameId[],game:GameId,available:readonly GameId[]):readonly GameId[]{
 if(!GAME_IDS.includes(game)||!available.includes(game)||previous.includes(game))return previous;
 return [...previous,game];
}
export function gameRewards(completed:readonly GameId[],available:readonly GameId[]){
 const ids=GAME_IDS.filter(id=>available.includes(id));
 const count=ids.filter(id=>completed.includes(id)).length;
 return {count,total:ids.length,all:ids.length>0&&count===ids.length,entries:ids.map(id=>({id,earned:completed.includes(id)}))};
}
