/** Timing for local storyboard narration. No cloud speech or media recording. */
export const CARTOON_RATES=[0.75,0.9,1,1.15] as const;
export type CartoonRate=typeof CARTOON_RATES[number];
export function validCartoonRate(value:number):CartoonRate{
 return CARTOON_RATES.includes(value as CartoonRate)?value as CartoonRate:0.9;
}
export function shouldAdvanceCartoon(elapsed:number,minimum:number,speaking:boolean,rate:number):boolean{
 if(!Number.isFinite(elapsed)||!Number.isFinite(minimum)||minimum<=0||elapsed<0)return false;
 // Keep the picture visible for its full planned duration, even if narration
 // finishes early. A bounded watchdog handles missing speech events.
 const speed=validCartoonRate(rate);
 return elapsed >= (speaking?Math.max(minimum*2/speed,30):minimum);
}
