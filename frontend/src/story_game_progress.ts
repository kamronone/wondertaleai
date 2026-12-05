/** Ignore duplicate or stale navigation events from a previously rendered round. */
export function advanceAnsweredRound(current:number,expected:number,total:number,solved:boolean):number{
 if(!Number.isSafeInteger(current)||!Number.isSafeInteger(expected)||!Number.isSafeInteger(total)||
    current!==expected||current<0||current>=total||solved!==true)return current;
 return current+1;
}
