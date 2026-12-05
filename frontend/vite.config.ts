import {existsSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {dirname,resolve} from "node:path";
import { defineConfig } from 'vite';

// Publish only non-sensitive build metadata. Never expose API secrets or tokens.
const ref=(process.env.COMMIT_REF || process.env.GITHUB_SHA || "").trim();
const sha=/^[0-9a-f]{7,40}$/i.test(ref)?ref.slice(0,10):"local";
const source=(process.env.BRANCH || "").trim();
const artworkRoot=dirname(fileURLToPath(import.meta.url));
const rapunzelPngComplete=Array.from({length:8},(_,i)=>
  resolve(artworkRoot,"public","images","classics","rapunzel","pages",`page-${i+1}.png`)
).every(path=>existsSync(path));
const snowWhitePngComplete=Array.from({length:8},(_,i)=>
  resolve(artworkRoot,"public","images","classics","snow-white","pages",`page-${i+1}.png`)
).every(path=>existsSync(path));
const branch=/^[A-Za-z0-9._/-]{1,100}$/.test(source)?source:"local";

export default defineConfig({
  server:{port:5173,host:process.env.VITE_ENABLE_ANALYTICS_LOCAL_SANDBOX==="true"?"127.0.0.1":true,proxy:process.env.VITE_ENABLE_ANALYTICS_LOCAL_SANDBOX==="true"?{"/api/billing/admin/analytics":{target:"http://127.0.0.1:8765",changeOrigin:false}}:undefined},
  // Stable framework chunk can be reused by browsers across application updates.
  // Vite emits modulepreload references in the HTML; the PWA installs them
  // together with the entry bundle.
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          const normalized = id.replaceAll(String.fromCharCode(92), "/");
          if (/\/node_modules\/(?:react|react-dom|scheduler)\//.test(normalized)) {
            return "react-runtime";
          }
        }
      }
    }
  },
  define:{
    __WONDERTALE_BUILD_SHA__:JSON.stringify(sha),
    __WONDERTALE_BUILD_BRANCH__:JSON.stringify(branch),
    __RAPUNZEL_PNG_READY__:JSON.stringify(rapunzelPngComplete&&process.env.VITE_RAPUNZEL_PNG_READY!=="false"),
    __SNOW_WHITE_PNG_READY__:JSON.stringify(snowWhitePngComplete)
  }
});
