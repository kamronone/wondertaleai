/** Pure local games using the currently opened book. No persistence or network. */
export type GameLang="ru"|"uz"|"en";
export type WordRound={answer:string;choices:string[]};
const distractors:Record<GameLang,readonly string[]>={
 ru:["радуга","корабль","солнышко","дракон","пианино","планета","волшебство","приключение","карандаш","путешествие","телескоп","барабан","аквариум","снежинка","карусель"],
 uz:["kamalak","kemalar","quyoş","ajdarho","musiqa","sayyora","sehrgar","sarguzaşt","qalamlar","sayohat","teleskop","baraban","akvarium","qorparça","karusel"],
 en:["rainbow","spaceship","sunshine","dragon","piano","planet","magical","adventure","pencils","journey","telescope","drummer","aquarium","snowflake","carousel"]
};
function tokens(text:string){
 return (text.normalize("NFC").replace(/[‘’ʻʼ`]/g,"'").toLocaleLowerCase().match(/\p{L}+(?:'\p{L}+)*/gu)??[]);
}
export function wordRounds(pages:readonly {text:string}[],lang:GameLang):WordRound[]{
 const words=[...new Set(pages.slice(0,20).flatMap(p=>tokens(p.text)))];
 const absent=distractors[lang].filter(w=>!words.includes(w));
 if(absent.length<2)return [];
 const good=words.filter(w=>w.replace(/'/g,"").length>=5&&w.length<=18);
 return good.slice(0,5).map((answer,i)=>{
  const choices=[absent[i%absent.length],absent[(i+1)%absent.length]];
  choices.splice(i%3,0,answer);
  return {answer,choices};
 });
}
export type OrderRound={first:string;second:string};
export function orderRounds(pages:readonly {text:string}[]):OrderRound[]{
 const snippets=pages.slice(0,20).map(p=>p.text.trim().replace(/\s+/g," ").split(" ").slice(0,12).join(" "));
 const valid=snippets.map((text,index)=>({text,index})).filter(p=>p.text.length>=12&&snippets.filter(s=>s===p.text).length===1);
 const rounds:OrderRound[]=[];
 for(let i=0;i+1<valid.length&&rounds.length<4;i+=2)rounds.push({first:valid[i].text,second:valid[i+1].text});
 return rounds;
}
