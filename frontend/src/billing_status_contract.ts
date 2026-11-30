/** The public API currently exposes proposed prices and a separate daily AI pilot.
 * Unknown or live billing states must not be displayed using the preview contract.
 */
export type BillingStatus={
 plan:"free";subscription_status:"not_available";payments_enabled:false;
 ai_pilot_access:boolean;ai_daily_limit:number;ai_used_today:number;
 ai_remaining_today:number;quota_timezone:"UTC";quota_period:"daily";pricing_is_proposed:true;
};
export function parseProposedBillingStatus(value:unknown):BillingStatus{
 if(!value||typeof value!=="object"||Array.isArray(value))throw Error("Invalid billing status");
 const v=value as Record<string,unknown>;
 const nonnegative=(n:unknown):n is number=>typeof n==="number"&&Number.isSafeInteger(n)&&n>=0;
 if(v.plan!=="free"||v.subscription_status!=="not_available"||v.payments_enabled!==false||
    v.pricing_is_proposed!==true||v.quota_timezone!=="UTC"||v.quota_period!=="daily"||
    typeof v.ai_pilot_access!=="boolean"||!nonnegative(v.ai_daily_limit)||
    !nonnegative(v.ai_used_today)||!nonnegative(v.ai_remaining_today)||
    v.ai_daily_limit!==(v.ai_pilot_access?2:0)||
    v.ai_remaining_today>Math.max(0,v.ai_daily_limit-v.ai_used_today))
  throw Error("Invalid billing status");
 return {plan:"free",subscription_status:"not_available",payments_enabled:false,
  ai_pilot_access:v.ai_pilot_access,ai_daily_limit:v.ai_daily_limit,
  ai_used_today:v.ai_used_today,ai_remaining_today:v.ai_remaining_today,
  quota_timezone:"UTC",quota_period:"daily",pricing_is_proposed:true};
}
