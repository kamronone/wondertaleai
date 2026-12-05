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
/** Compare equivalent spelling without changing the text shown to children. */
function wordKey(word:string,lang:GameLang):string{
 const value=word.normalize("NFKC").toLowerCase();
 return lang==="uz"?value.replace(/o'/g,"ö").replace(/g'/g,"ğ").replace(/sh/g,"ş").replace(/ch/g,"ç"):
  lang==="ru"?value.replace(/ё/g,"е"):value;
}
export function wordRounds(pages:readonly {text:string}[],lang:GameLang):WordRound[]{
 const chapters=pages.slice(0,20).map(p=>tokens(p.text));
 const present=new Set(chapters.flat().map(word=>wordKey(word,lang)));
 const absent=distractors[lang].filter(w=>!present.has(wordKey(w,lang)));
 if(absent.length<2)return [];
 const selected:string[]=[];
 const used=new Set<string>();
 const good=(word:string)=>word.replace(/'/g,"").length>=5&&word.length<=18;
 const take=(words:string[])=>{
  const answer=words.find(word=>good(word)&&!used.has(wordKey(word,lang)));
  if(answer){selected.push(answer);used.add(wordKey(answer,lang));}
 };
 // Sample across the story first, then fill from remaining vocabulary.
 const count=Math.min(5,chapters.length);
 for(let i=0;i<count;i++){
  const index=count===1?0:Math.round(i*(chapters.length-1)/(count-1));
  take(chapters[index]);
 }
 while(selected.length<5){
  const previous=selected.length;
  take(chapters.flat());
  if(selected.length===previous)break;
 }
 return selected.map((answer,i)=>{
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
