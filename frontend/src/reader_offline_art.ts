/** User-triggered offline download of public classic illustrations only.
 * Never fetch, store or enumerate private books, account media or user uploads.
 */
export const OFFLINE_STORY_CACHE="wondertale-offline-stories-v1";
const supported=new Set(["red-hood","cinderella","three-pigs","rapunzel"]);
const animations:Record<string,string[]>={
  "red-hood":["red-hood-walk-wave"],
  "cinderella":["cinderella-walking"],
  "three-pigs":["three-pigs-building","three-pigs-wolf"]
};
export function canDownloadClassicArt(id:string|undefined):boolean{
  return typeof id==="string"&&supported.has(id);
}
export function classicOfflineArtUrls(id:string):string[]{
  if(!supported.has(id))return [];
  const pages=Array.from({length:8},(_,i)=>`/images/classics/${id}/pages/page-${i+1}.png`);
  const gifs=(animations[id]||[]).map(name=>`/images/classics/${id}/animations/${name}.gif`);
  return [...pages,...gifs];
}
// Serialize mutations for a book, including across tabs where Web Locks exist.
// The fallback queue is scoped to this JavaScript context only.
const bookOperations=new Map<string,Promise<void>>();
function withBookLock<T>(id:string,operation:()=>Promise<T>):Promise<T>{
  const previous=bookOperations.get(id)||Promise.resolve();
  const next=previous.then(()=>navigator.locks?.request
    ? navigator.locks.request(OFFLINE_STORY_CACHE+":"+id,operation)
    : operation());
  const tail=next.then(()=>{},()=>{});
  bookOperations.set(id,tail);
  void tail.then(()=>{if(bookOperations.get(id)===tail)bookOperations.delete(id);});
  return next;
}
function validArt(response:Response|undefined,expected:string):boolean{
  if(!response||response.status!==200||response.redirected||response.headers.has("Content-Range"))return false;
  const type=(response.headers.get("content-type")||"").split(";")[0].trim().toLowerCase();
  const policy=response.headers.get("Cache-Control")||"";
  return type===expected&&!/(?:^|,)\s*(?:private|no-store)(?:\s|=|,|$)/i.test(policy);
}
export async function hasClassicOfflineArt(id:string):Promise<boolean>{
  if(!canDownloadClassicArt(id)||!("caches" in window))return false;
  try{return await withBookLock(id,async()=>{
      const cache=await caches.open(OFFLINE_STORY_CACHE);
      for(const url of classicOfflineArtUrls(id).slice(0,8)){
        const response=await cache.match(url);
        if(!validArt(response,"image/png"))return false;
      }
      return true;
  });}catch{return false;}
}
export async function downloadClassicOfflineArt(id:string):Promise<{saved:number;total:number}>{
  if(!canDownloadClassicArt(id))throw new Error("UNSUPPORTED_BOOK");
  if(!("caches" in window))throw new Error("CACHE_UNAVAILABLE");
  return withBookLock(id,async()=>{
    const cache=await caches.open(OFFLINE_STORY_CACHE);
    const urls=classicOfflineArtUrls(id);
    let saved=0;
    const added:string[]=[];
    for(const url of urls){
      const expected=url.endsWith(".gif")?"image/gif":"image/png";
      // Keep an already verified image usable even when connection drops.
      let cached:Response|undefined;
      try{cached=await cache.match(url);}catch{
        // Do not overwrite or delete an entry whose previous state is unknown.
        if(url.endsWith(".png")){
          await Promise.allSettled(added.map(path=>cache.delete(path)));
          throw new Error("OFFLINE_IMAGE_FAILED");
        }
        continue;
      }
      const validCached=validArt(cached,expected);
      const alreadyCached=validCached;
      if(!navigator.onLine&&validCached){saved++;continue;}
      try{
        const response=await fetch(url,{credentials:"omit",cache:"no-cache",redirect:"error"});
        if(!validArt(response,expected))throw new Error("INVALID_ART");
        await cache.put(url,response);
        if(!alreadyCached)added.push(url);
        saved++;
      }catch{
        // A verified previously downloaded page remains usable even if refresh fails.
        if(validCached){saved++;continue;}
        // Missing animations are optional, but every static story page is required.
        if(url.endsWith(".png")){
          // Roll back only entries added by this attempt, preserving older downloads.
          await Promise.allSettled(added.map(path=>cache.delete(path)));
          throw new Error("OFFLINE_IMAGE_FAILED");
        }
      }
    }
    return {saved,total:urls.length};
  });
}
export async function clearClassicOfflineArt(id:string):Promise<void>{
  if(!canDownloadClassicArt(id)||!("caches" in window))return;
  await withBookLock(id,async()=>{
    const cache=await caches.open(OFFLINE_STORY_CACHE);
    await Promise.all(classicOfflineArtUrls(id).map(url=>cache.delete(url)));
  });
}
