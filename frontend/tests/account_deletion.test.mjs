import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const read=path=>readFileSync(new URL(path,import.meta.url),"utf8");
test("deletion requires explicit confirmation and password, without duplicate submission",()=>{
 const panel=read("../src/AccountDeletionPanel.tsx");
 assert.ok(panel.includes('useState(false)'));
 assert.ok(panel.includes('!available||!confirmed||password.length<12||inFlight.current'));
 assert.ok(panel.includes('setPassword("");setConfirmed(false)'));
 assert.ok(panel.includes('type="password"'));
 assert.ok(panel.includes('type="checkbox"'));
 assert.ok(panel.includes('await onDelete(current)'));
});
test("account cleanup follows confirmed deletion and preserves independent local books",()=>{
 const main=read("../src/main.tsx"),api=read("../src/private_library.ts");
 const deletion=main.slice(main.indexOf("const deleteCurrentParent="),main.indexOf("const syncSaved="));
 assert.ok(api.includes('fetchWithToken(api,"/api/me/delete",token,{method:"POST"'));
 assert.ok(api.includes('if(response.status!==204)throw Error'));
 assert.ok(deletion.indexOf('await deleteParentAccount')<deletion.indexOf('writePendingMetadata(owner,{progress:{},favorites:{}})'));
 assert.ok(deletion.includes('if(sessionEpoch.current!==epoch)return'));
 assert.ok(deletion.includes('setBooks(getDemoBooks())'));
 assert.ok(deletion.includes('offlineOwner.current=null'));
 assert.ok(!deletion.includes('localStorage.clear'));
});
