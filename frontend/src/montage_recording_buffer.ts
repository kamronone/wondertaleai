/** Bound recorded media in memory; a spontaneous stop is never a successful export. */
export const MAX_MONTAGE_BYTES=64*1024*1024;

export function createMontageBuffer(limit=MAX_MONTAGE_BYTES){
 let chunks:Blob[]=[];
 let size=0,allowed=false,closed=false;
 if(!Number.isSafeInteger(limit)||limit<1||limit>MAX_MONTAGE_BYTES)throw new Error("Invalid limit");
 const discard=()=>{closed=true;chunks=[];size=0;};
 return {
  append(chunk:Blob){
   if(closed)throw new Error("Recording closed");
   if(size+chunk.size>limit){discard();throw new Error("Recording size exceeded");}
   if(chunk.size){chunks.push(chunk);size+=chunk.size;}
  },
  allowFinish(){if(closed)throw new Error("Recording closed");allowed=true;},
  finish(mime:string){
   if(closed||!allowed||!size||!/^video\/(mp4|webm)(?:;|$)/i.test(mime)){
    discard();throw new Error("Incomplete video");
   }
   const blob=new Blob(chunks,{type:mime});
   discard();
   return blob;
  },
  discard
 };
}
