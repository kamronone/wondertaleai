export const metricGroups={
 accounts:["linked"],quests:["created","active","attempts","perfect"],kingdom:["wallets","unlocks"],
 pet:["players","actions"],gifts:["created","received"],tasks:["attempts","badges"],
 notifications:["subscriptions","queued","claimed","sent","uncertain","cancelled"]
} as const;
export type GroupId=keyof typeof metricGroups;
export type Group={enabled:boolean;counts:Record<string,number>|null};
export type Overview={mode:"preview";checked_at:string;bot_configured:boolean;webhook_enabled:boolean;worker_health:"unknown";broadcast_available:false;groups:Record<GroupId,Group>};
export function parseTelegramOverview(raw:unknown):Overview|null{
 if(!raw||typeof raw!=="object")return null;
 const v=raw as Overview;
 if(v.mode!=="preview"||typeof v.checked_at!=="string"||!Number.isFinite(Date.parse(v.checked_at))||typeof v.bot_configured!=="boolean"||typeof v.webhook_enabled!=="boolean"||v.worker_health!=="unknown"||v.broadcast_available!==false||!v.groups)return null;
 for(const [key,fields] of Object.entries(metricGroups)){
  const group=v.groups[key as GroupId];
  if(!group||typeof group.enabled!=="boolean")return null;
  if(!group.enabled){if(group.counts!==null)return null;continue;}
  if(!group.counts||!fields.every(f=>Number.isSafeInteger(group.counts?.[f])&&Number(group.counts?.[f])>=0))return null;
 }
 return v;
}
