export type ChildProgressBook={book_id:string;page:number;page_count:number};
export type ChildProgress={id:string;nickname:string;books:ChildProgressBook[]};
const uuid=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
export function parseChildProgress(value:unknown):ChildProgress[]{
 if(!value||typeof value!=="object")throw Error("Invalid progress");
 const r=value as Record<string,unknown>;
 if(r.source!=="parent_entered"||!Array.isArray(r.children)||r.children.length>5)throw Error("Invalid progress");
 const ids=new Set<string>();
 return r.children.map(child=>{
  if(!child||typeof child.id!=="string"||!uuid.test(child.id)||ids.has(child.id)||typeof child.nickname!=="string"||!child.nickname.trim()||child.nickname.length>45||!Array.isArray(child.books)||child.books.length>100)throw Error("Invalid child");
  ids.add(child.id);
  const books=new Set<string>();
  const records=child.books.map((book:ChildProgressBook)=>{
   if(!book||typeof book.book_id!=="string"||!uuid.test(book.book_id)||books.has(book.book_id)||!Number.isSafeInteger(book.page)||!Number.isSafeInteger(book.page_count)||book.page<1||book.page_count>30||book.page>book.page_count)throw Error("Invalid book");
   books.add(book.book_id);
   return {book_id:book.book_id,page:book.page,page_count:book.page_count};
  });
  return {id:child.id,nickname:child.nickname,books:records};
 });
}

/** Reconcile the editor with a fresh server snapshot, never a stale draft. */
export function readingSelection(rows:readonly ChildProgress[],books:readonly {id:string;pages:readonly unknown[]}[],child:string,book:string){
 const chosen=rows.find(row=>row.id===child);
 if(!chosen)return {child:"",book:"",page:1};
 const selected=books.find(row=>row.id===book&&row.pages.length>=1&&row.pages.length<=30);
 if(!selected)return {child,book:"",page:1};
 const entry=chosen.books.find(row=>row.book_id===book);
 return {child,book,page:entry&&entry.page_count===selected.pages.length?entry.page:1};
}
