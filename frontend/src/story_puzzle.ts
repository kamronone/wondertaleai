/** Swap puzzle. Any permutation is solvable by pairwise swaps. */
export type PuzzleSize=2|3;
export type PuzzleState={size:PuzzleSize;tiles:number[];selected:number|null;moves:number};
export function solvedPuzzle(state:PuzzleState):boolean{
 return state.tiles.length===state.size*state.size&&state.tiles.every((tile,index)=>tile===index);
}
export function createPuzzle(size:PuzzleSize,random:()=>number=Math.random):PuzzleState{
 if(size!==2&&size!==3)throw Error("Invalid puzzle size");
 const tiles=Array.from({length:size*size},(_,i)=>i);
 for(let i=tiles.length-1;i>0;i--){
  const value=random();
  if(!Number.isFinite(value)||value<0||value>=1)throw Error("Invalid random value");
  const j=Math.floor(value*(i+1));
  [tiles[i],tiles[j]]=[tiles[j],tiles[i]];
 }
 if(tiles.every((tile,index)=>tile===index))[tiles[0],tiles[1]]=[tiles[1],tiles[0]];
 return {size,tiles,selected:null,moves:0};
}
export function selectPuzzleTile(state:PuzzleState,index:number):PuzzleState{
 if(!Number.isInteger(index)||index<0||index>=state.tiles.length||solvedPuzzle(state))return state;
 if(state.selected===null)return {...state,selected:index};
 if(state.selected===index)return {...state,selected:null};
 const tiles=[...state.tiles];
 [tiles[index],tiles[state.selected]]=[tiles[state.selected],tiles[index]];
 return {...state,tiles,selected:null,moves:state.moves+1};
}
export function puzzleTilePosition(tile:number,size:PuzzleSize):string{
 return ((tile%size)*100/(size-1))+"% "+(Math.floor(tile/size)*100/(size-1))+"%";
}
