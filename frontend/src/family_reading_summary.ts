/** Account-wide snapshot of the currently loaded library, not a per-child report. */
type BookSnapshot={id:string;pages:readonly unknown[];lastPage?:number;favorite?:boolean};
export function familyReadingSummary(books:readonly BookSnapshot[]){
 const unique=new Map<string,BookSnapshot>();
 for(const book of books)if(book.id&&!unique.has(book.id)&&Array.isArray(book.pages)&&book.pages.length>0)unique.set(book.id,book);
 let inProgress=0,finalPage=0,favorites=0;
 for(const book of unique.values()){
  const last=book.lastPage;
  if(typeof last==="number"&&Number.isSafeInteger(last)&&last>=0&&last<book.pages.length){
   if(book.pages.length>1&&last===book.pages.length-1)finalPage++;
   else if(last>0)inProgress++;
  }
  if(book.favorite===true)favorites++;
 }
 return {books:unique.size,inProgress,finalPage,favorites};
}
