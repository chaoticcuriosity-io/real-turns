// Verify the public site offline against the reported aggregate data.
const fs = require("node:fs");
const assert = require("node:assert/strict");
const {JSDOM} = require("jsdom");
function read(file) { return fs.readFileSync(file,"utf8").replace(/^\uFEFF/,""); }
function csv(stem) {
  const [head, ...data] = read("results/"+stem+".csv").trim().split(/\r?\n/);
  const keys = head.split(",");
  return data.map(s=>{
    const parts=s.split(",");
    assert.equal(keys.length,parts.length);
    return Object.fromEntries(keys.map((k,i)=>[k,parts[i]]));
  });
}
const dom = new JSDOM(read("docs/index.html"),{runScripts:"outside-only"});
const w=dom.window, doc=w.document;
const $=s=>doc.querySelector(s), all=s=>[...doc.querySelectorAll(s)];
const ids=all("[id]").map(x=>x.id);
assert.equal(ids.length,new Set(ids).size);
assert.equal(doc.documentElement.lang,"en");
assert.ok($("meta[http-equiv='Content-Security-Policy']").content.includes("default-src 'none'"));
assert.equal(all("script:not([src]),iframe,object,embed").length,0);
for (const el of all("a")) {
  const href=el.getAttribute("href");
  if (href.startsWith("#")) assert.ok(ids.includes(href.slice(1)),href);
  else if(href.startsWith("https://github.com/chaoticcuriosity-io/real-turns/blob/main/")) {
    const file=href.split("/blob/main/")[1].split("#")[0];
    assert.ok(fs.existsSync(file),file);
  } else if (!href.includes(":")) assert.ok(fs.existsSync("docs/"+href.split("#")[0]),href);
}
for(const s of all("script")){
  assert.ok(/^[a-z]+\.js$/.test(s.src));
  w.eval(read("docs/"+s.src));
}
assert.ok(!$("#interactive").hidden);
const original=csv("answer_order");
assert.equal(original.length,48);
for(const btn of all("button[data-model]")){
  btn.click();
  const model=btn.dataset.model;
  assert.equal(btn.getAttribute("aria-pressed"),"true");
  for(const sorting of ["letters","full","diff"]){
    $("#sort").value=sorting;
    $("#sort").dispatchEvent(new w.Event("change"));
    const rows=all("#rows button");
    assert.equal(rows.length,24);
    assert.equal(new Set(rows.map(r=>r.dataset.order)).size,24);
    let previous=Infinity, last="";
    for(const b of rows){
      const c=original.find(r=>r.model===model&&r.order===b.dataset.order);
      assert.ok(c);
      const full=+c.full_flags, top=+c.bm1_flags;
      const key=sorting==="full"?full:sorting==="diff"?Math.abs(full-top):0;
      assert.ok(previous>key||(previous===key&&last<c.order));
      previous=key;last=c.order;
      b.click();
      assert.equal(b.getAttribute("aria-pressed"),"true");
      assert.equal(all("#rows button[aria-pressed=true]").length,1);
      assert.deepEqual([...b.querySelectorAll(".count")].map(t=>+t.textContent),[full,top]);
      assert.deepEqual([...b.querySelectorAll(".track i")].map(t=>Math.round(parseFloat(t.style.width)*82/100)),[full,top]);
      const summary=$("#readout").textContent;
      assert.ok(summary.includes(c.order)&&summary.includes("Full "+full+" / 82")&&summary.includes("Top one "+top+" / 82"));
      assert.equal(summary.includes("FP32"),Boolean(c.full_fp32_extreme));
      if(c.full_fp32_extreme)assert.ok(summary.includes("flagged "+c.full_fp32_extreme+"/82"));
    }
  }
}
const tr=csv("transfer_primary");
const table=all("#transfer-counts tbody tr");
assert.equal(table.length,tr.length);
for(let i=0;i<table.length;i++){
  const r=tr[i];
  const vals=[...table[i].cells].slice(1).map(x=>Number(x.textContent));
  assert.deepEqual(vals,[+r.n,+r.low_flags,+r.high_flags,Math.round(1000*Number(r.delta))/10]);
}
const meters=all("#findings meter");
const rec=csv("recency").filter(r=>r.source==="pi"&&r.split==="test"&&r.kind==="tool"&&r.tier==="clean");
assert.deepEqual(meters.map(m=>[m.value,m.max]),["bm1","scope","bm3","union"].map(v=>[+rec.find(r=>r.view===v).hits,82]));
console.log("Site passed. 144 selection and sorting checks, pilot meters, paired transfer table, local links and script origins.");
dom.window.close();
