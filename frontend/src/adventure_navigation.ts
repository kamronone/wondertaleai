import {telegramAssertion} from "./telegram_account";
export const adventureTitle={ru:"Приключения",uz:"Sarguzashtlar",en:"Adventures"} as const;
export const adventureIds=["quests","kingdom","gifts","collection","tasks"] as const;
export type AdventureId=typeof adventureIds[number];
export const enabledAdventures:Record<AdventureId,boolean>={
 quests:import.meta.env.VITE_ENABLE_STORY_QUESTS==="true",
 kingdom:import.meta.env.VITE_ENABLE_MAGIC_KINGDOM==="true",
 gifts:import.meta.env.VITE_ENABLE_WONDERGIFT==="true",
 collection:import.meta.env.VITE_ENABLE_WONDERCOLLECTION==="true",
 tasks:import.meta.env.VITE_ENABLE_WONDERTASKS==="true",
};
export const ADVENTURE_HUB_ENABLED=import.meta.env.VITE_ENABLE_ADVENTURE_HUB==="true"&&Object.values(enabledAdventures).some(Boolean);
export function parseAdventureLaunch(raw:string):"quests"|"gifts"|null{
 const v=new URLSearchParams(raw).get("start_param");
 return v&&/^q_[A-Za-z0-9_-]{32}$/.test(v)?"quests":v&&/^g_[A-Za-z0-9_-]{32}$/.test(v)?"gifts":null;
}
export function adventureLaunch():AdventureId|null{
 if(!ADVENTURE_HUB_ENABLED||import.meta.env.VITE_ENABLE_TELEGRAM!=="true")return null;
 const raw=telegramAssertion()??new URLSearchParams(location.hash.slice(1)).get("tgWebAppData");
 const kind=raw?parseAdventureLaunch(raw):null;
 return kind&&enabledAdventures[kind]?kind:null;
}
