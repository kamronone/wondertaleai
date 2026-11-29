import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
const source=readFileSync(new URL("../src/BillingDashboard.tsx",import.meta.url),"utf8");
const css=readFileSync(new URL("../src/billing-dashboard.css",import.meta.url),"utf8");
test("admin navigation has a normal-flow mobile exit and accessible controls",()=>{
 assert.match(source,/className="admin-sidebar-head"/);
 assert.match(source,/className="admin-mobile-exit" href="\/" aria-label=/);
 assert.match(source,/aria-pressed=\{section===key\}/);
 assert.match(css,/\.admin-mobile-exit\{display:none\}/);
 assert.match(css,/\.admin-exit\{display:none\}\.admin-mobile-exit\{display:grid/);
 assert.doesNotMatch(css,/\.admin-exit\{[^}]*position:absolute/);
});
test("finance summary keeps export and active plans in compact panels",()=>{
 assert.match(source,/className="billing-filters admin-report-heading"/);
 assert.match(source,/className="admin-plan-list"/);
 assert.match(source,/onClick=\{exportCsv\}/);
 assert.match(css,/\.admin-shell \.admin-report-heading \.admin-export\{[^}]*min-height:44px/);
 assert.match(css,/\.admin-shell \.admin-plan-list\{[^}]*min-width:0/);
});

test("narrow admin layouts preserve readable controls and wrap long content",()=>{
 assert.match(css,/\.admin-shell \.admin-header h1\{overflow-wrap:anywhere\}/);
 assert.match(css,/\.admin-shell \.admin-pagination\{flex-wrap:wrap\}/);
 assert.match(css,/\.admin-shell \.admin-event-list article>\*\{min-width:0;overflow-wrap:anywhere\}/);
 assert.match(css,/\.admin-shell \.admin-record-list select\{font-size:16px;min-height:44px\}/);
 assert.match(css,/@media\(max-width:350px\)\{\s*\.admin-shell \.admin-filter-actions\{grid-template-columns:minmax\(0,1fr\)\}/);
});
