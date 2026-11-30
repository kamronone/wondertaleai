/** Timing decisions for a server-issued lease. Never extend the server grant. */
export function remainingLeaseMs(seconds:number,elapsedMs:number):number{
 if(!Number.isInteger(seconds)||seconds<0||seconds>30||!Number.isFinite(elapsedMs)||elapsedMs<0)return 0;
 return Math.max(0,seconds*1000-elapsedMs-250);
}
export function nextLeaseRetryMs(remainingSeconds:number|null,dayResetsIn:number):number{
 if(remainingSeconds!==null&&remainingSeconds>0)return 1000;
 return Math.max(1000,Math.min(30000,dayResetsIn*1000));
}

/** Both clocks must agree that the grant has not expired, including after sleep. */
export function leaseStillValid(monotonicDeadline:number,wallDeadline:number,monotonicNow:number,wallNow:number):boolean{
 return [monotonicDeadline,wallDeadline,monotonicNow,wallNow].every(Number.isFinite)&&
  monotonicNow>=0&&wallNow>=0&&monotonicNow<monotonicDeadline&&wallNow<wallDeadline;
}
