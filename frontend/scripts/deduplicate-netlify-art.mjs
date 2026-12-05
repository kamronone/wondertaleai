// Remove only verified duplicate public artwork from the Netlify build.
import {readFile, lstat, unlink} from "node:fs/promises";
import {join, resolve} from "node:path";
import {fileURLToPath} from "node:url";

export async function deduplicateRedHood(dist){
 const root=join(dist,"images","classics","red-hood");
 const verified=[];
 // Validate every pair before removing anything. Never modify the source PNGs.
 for(let page=1;page<=8;page++){
  const name="page-"+page+".png";
  const canonical=join(root,"pages",name),legacy=join(root,"watercolor",name);
  const [primary,alias]=await Promise.all([lstat(canonical),lstat(legacy)]);
  if(!primary.isFile()||!alias.isFile()||primary.size===0||primary.size!==alias.size)
   throw Error("Unverified artwork duplicate: "+name);
  const [a,b]=await Promise.all([readFile(canonical),readFile(legacy)]);
  if(!a.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10]))||!a.equals(b))
   throw Error("Unverified artwork duplicate: "+name);
  verified.push({path:legacy,bytes:b.length});
 }
 for(const entry of verified)await unlink(entry.path);
 return {removed:verified.length,bytes:verified.reduce((sum,entry)=>sum+entry.bytes,0)};
}

if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)&&process.env.WT_NETLIFY_DEDUP==="1"){
 console.log("Netlify artwork deduplication:",await deduplicateRedHood(fileURLToPath(new URL("../dist/",import.meta.url))));
}
