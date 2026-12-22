// All search tests use the actual public history and its assigned files.
const fs=require("node:fs");
const assert=require("node:assert/strict");
const {JSDOM}=require("jsdom");
const read=f=>fs.readFileSync(f,"utf8").replace(/^\uFEFF/,"");
const dom=new JSDOM(read("docs/history.html"),{runScripts:"outside-only",url:"https://test.invalid/history.html#study-42"});
const w=dom.window, d=w.document;
const id=s=>d.getElementById(s);
const all=s=>[...d.querySelectorAll(s)];
const visible=()=>all("article:not([hidden])");
const [head,...actions]=read("HISTORY.csv").trim().split(/\r?\n/).map(r=>r.split(","));
assert.equal(head.join(","),"study,role,file,sequence,commit,utc,action,blob");
assert.ok(id("filters").hidden);
assert.equal(all("article").length,new Set(actions.map(r=>r[0])).size);
assert.equal(all("li").length,actions.length);
assert.equal(new Set(all("[id]").map(x=>x.id)).size,all("[id]").length);
for(const [key,role,file,seq,commit,date,op,blob] of actions){
  const candidates=[...id("study-"+key).querySelectorAll("li")].filter(el=>
    el.dataset.role===role && el.dataset.sha===commit && el.querySelector("a").href.endsWith("/"+file));
  assert.equal(candidates.length,1);
  assert.equal(candidates[0].querySelector("time").dateTime,date);
  assert.equal(candidates[0].querySelector("a").href.includes("/main/"),role==="table");
  assert.match(candidates[0].textContent,op==="M"?/edited/:/added/);
}
w.eval(read("docs/history.js"));
assert.equal(id("filters").hidden,false);
assert.equal(id("study-42").querySelector("details").open,true);
const search=s=>{id("query").value=s;id("query").dispatchEvent(new w.Event("input"));};
const filter=s=>{id("status").value=s;id("status").dispatchEvent(new w.Event("change"));};
const shown=()=>visible().map(x=>x.id.slice(6)).sort();
for(const mode of ["plan","table"]){
  filter(mode+"-edit");
  assert.deepEqual(shown(),[...new Set(actions.filter(a=>a[1]===mode && a[6]==="M").map(a=>a[0]))].sort());
}
filter("later");
assert.ok(shown().includes("42") && !shown().includes("04A"));
filter("coincides");
assert.ok(shown().includes("04A"));
filter("together");
assert.deepEqual(shown(),["01","01A"]);
id("clear").click();
for(const text of ["42","42c-prior-use.md","04d2a0c","offers_links.csv"]) {
  search(text);
  assert.deepEqual(shown(),["42"]);
}
filter("pending");
assert.equal(visible().length,0);
assert.match(id("matches").textContent,/No matching/);
w.location.hash="#study-57";
w.dispatchEvent(new w.Event("hashchange"));
assert.ok(id("study-57").querySelector("details").open);
assert.equal(visible().length,all("article").length);
search("01");
assert.deepEqual(shown(),["01"]);
id("clear").click();
assert.equal(d.activeElement,id("query"));
assert.ok(all("a").every(a=>a.href.startsWith("https://test.invalid/") ||
  a.href.startsWith("https://github.com/chaoticcuriosity-io/real-turns/") ||
  a.href.startsWith("https://raw.githubusercontent.com/chaoticcuriosity-io/real-turns/")));
console.log("Checked history links, roles, dates, revisions and filters across",actions.length,"file events.");
dom.window.close();
