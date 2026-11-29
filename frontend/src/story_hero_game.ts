/** Curated classic-hero questions, independent of personal story data. */
export type HeroId="red-hood"|"cinderella"|"three-pigs"|"rapunzel";
type Localized={ru:string;uz:string;en:string};
export const HEROES:Record<HeroId,{name:Localized;clue:Localized;hint:Localized}>={
 "red-hood":{
 name:{ru:"Красная Шапочка",uz:"Qizil qalpoqça",en:"Little Red Riding Hood"},
 clue:{ru:"Кто шёл по лесу в гости к бабушке?",uz:"Kim örmon orqali buvisinikiga bordi?",en:"Who walked through the forest to visit Grandma?"},
 hint:{ru:"У этой героини красная шапочка.",uz:"Bu qahramonning qalpoqçasi qizil.",en:"This heroine wears a red hood."}},
 cinderella:{
 name:{ru:"Золушка",uz:"Zoluşka",en:"Cinderella"},
 clue:{ru:"Кто отправился на волшебный бал?",uz:"Kim sehrli bazmga bordi?",en:"Who went to a magical ball?"},
 hint:{ru:"Вспомни хрустальную туфельку.",uz:"Billur tufliçani esla.",en:"Remember the glass slipper."}},
 "three-pigs":{
 name:{ru:"Три поросёнка",uz:"Uçta çöçqaça",en:"Three little pigs"},
 clue:{ru:"Кто строил три маленьких домика?",uz:"Kim uçta uyça qurdi?",en:"Who built three little houses?"},
 hint:{ru:"Один домик был из кирпичей.",uz:"Uyçalardan biri ğiştdan qurilgan.",en:"One house was made of bricks."}},
 rapunzel:{
 name:{ru:"Рапунцель",uz:"Rapunsel",en:"Rapunzel"},
 clue:{ru:"У кого были очень длинные волосы и высокая башня?",uz:"Kimning juda uzun soçi va baland minorasi bor edi?",en:"Who had very long hair and a tall tower?"},
 hint:{ru:"Вспомни героиню из башни.",uz:"Minoradagi qahramonni esla.",en:"Remember the heroine in the tower."}}
};
export const HERO_IDS:readonly HeroId[]=["red-hood","cinderella","three-pigs","rapunzel"];
export type HeroRound={answer:HeroId;choices:HeroId[]};
export function heroRounds(random:()=>number=Math.random):HeroRound[]{
 function shuffle<T>(values:readonly T[]):T[]{
  const result=[...values];
  for(let i=result.length-1;i>0;i--){
   const n=random();
   if(!Number.isFinite(n)||n<0||n>=1)throw Error("Invalid random value");
   const j=Math.floor(n*(i+1));
   [result[i],result[j]]=[result[j],result[i]];
  }
  return result;
 }
 return shuffle(HERO_IDS).map(answer=>({answer,choices:shuffle([answer,...shuffle(HERO_IDS.filter(id=>id!==answer)).slice(0,2)])}));
}
