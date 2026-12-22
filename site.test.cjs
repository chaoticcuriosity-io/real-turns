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
assert.ok(!$("#cutcontrols").hidden);
for(const row of csv("transfer_primary")){
  $("#cutchoice").value=row.project+"_"+row.reader;
  $("#cutchoice").dispatchEvent(new w.Event("change"));
  const counts=csv("threshold_grid").filter(x=>x.project===row.project&&x.reader===row.reader);
  assert.equal(counts.length,101);
  for(const q of counts){
    $("#cutrange").value=q.cutoff_pct;
    $("#cutrange").dispatchEvent(new w.Event("input"));
    assert.deepEqual(all("#cutstats strong").map(x=>x.textContent),[q.low+"/"+q.n,q.high+"/"+q.n,q.delta]);
    assert.equal($("#cutvalue").textContent,(q.cutoff_pct/100).toFixed(2));
    assert.equal($("#cutmax").textContent,row.n);
    assert.ok($("#cutstats").textContent.includes(row.low_order)&&$("#cutstats").textContent.includes(row.high_order));
    assert.equal(Number($("#cutpoint").getAttribute("cy")),196-176*Number(q.low)/Number(q.n));
    assert.equal(Number($("#cutsquare").getAttribute("y")),196-176*Number(q.high)/Number(q.n)-6);
  }
  for(const btn of all("[data-cut]")) {
    btn.click();
    assert.equal($("#cutrange").value,btn.dataset.cut);
    assert.equal(btn.getAttribute("aria-pressed"),"true");
  }
}
console.log("Decision threshold curves, 404 paired count cells and cutoff controls passed.");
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
assert.ok(doc.querySelector("a[href='visibility.html#alarm-50']"));
dom.window.close();

// The explorer uses only safe numeric cells and fixed code permutations.
{
  const sheet = new JSDOM(read("docs/explorer.html"),{
    url:"https://example.invalid/explorer.html#pilot-q1-early-BCDA-CDBA",runScripts:"outside-only"
  });
  const w=sheet.window,d=w.document;
  const $=id=>d.getElementById(id);
  const choose=(id,value)=>{ $(id).value=value; $(id).dispatchEvent(new w.Event("change")); };
  const options=id=>[...$(id).options].map(o=>o.value);
  for (const b of d.querySelectorAll("script")) {
    const name=b.getAttribute("src");
    assert.match(name,/^[a-z]+\.js$/);
    w.eval(read("docs/"+name));
  }
  assert.equal(d.querySelectorAll("iframe,embed,object,script:not([src])").length,0);
  assert.equal($("figure").hidden,false);
  assert.equal($("assignment").value,"BCDA");
  assert.equal($("order").value,"CDBA");
  assert.equal($("full").textContent,"33");
  assert.equal($("one").textContent,"33");
  assert.match($("changes").textContent,/11 new alarms and 11 lost\. 22 of 82/);
  assert.equal($("verdicts").querySelector(".conflict b").textContent,"C");
  const data=w.ALARM_MATRIX,complete=fs.existsSync("results/menu_conditions.csv");
  assert.deepEqual(options("project"),complete?["pilot","mono","excel"]:["pilot"]);
  assert.equal(data.source,complete?"menu_conditions":"transfer_factorial");
  const code=r=>r.assignment||["ABCD","BCDA","CDAB","DABC"][+r.rotation];
  const key=r=>[r.project||"pilot",r.reader,code(r),r.meanings].join("/");
  const scores=new Map(csv(data.source).map(r=>[key(r)+"/"+r.view,+(r.alarms||r.flags)]));
  const pair=new Map(csv(complete?"menu_changes":"transfer_paired").map(r=>[key(r),r]));
  const edges=new Map(csv("adjacent_edges").map(e=>[key(e)+"/"+e.row,e]));
  assert.equal(edges.size,10368);
  const unique=new Set();
  let tests=0;
  for (const k of options("project")) for (const m of options("reader")) for (const f of options("family")) {
    choose("project",k); choose("reader",m); choose("family",f);
    const cells=[...d.querySelectorAll("button.cell")];
    const len={all:576,early:96,other:480}[f];
    assert.equal(cells.length,len);
    assert.equal(options("assignment").length,len/24);
    assert.equal(new Set(cells.map(b=>b.dataset.codes+b.dataset.order)).size,len);
    const signs=[0,0,0],diff=[],ties=[];
    for(const b of cells) {
      const a=b.dataset.codes,o=b.dataset.order,id=[k,m,a,o].join("/");
      const full=scores.get(id+"/full"),top=scores.get(id+"/bm1"),r=pair.get(id);
      const added=+(r.top_only||r.added),lost=+(r.full_only||r.lost);
      assert.equal(top-full,added-lost);
      assert.ok(b.getAttribute("aria-label").includes("Full "+full+", top one "+top+", "+added+" new and "+lost+" lost"));
      signs[Math.sign(top-full)+1]++;
      diff.push(top-full); if(top===full) ties.push(added);
      if(!unique.has(id)){
        b.click();
        assert.equal(+($("full").textContent),full); assert.equal(+($("one").textContent),top);
        assert.equal(Number($("gap").textContent.replace("−","-")),top-full);
        assert.ok($("changes").textContent.includes((added+lost)+" of "+r.n+" proposals"));
        assert.equal(b.getAttribute("aria-pressed"),"true");
        for (let j=0;j<3;j++) {
          const btn=$("swap"+j), e=edges.get(id+"/"+(j+1));
          assert.equal(btn.dataset.next,e.neighbor);
          assert.equal(btn.lastChild.textContent,e.gained+" new · "+e.lost+" lost");
          if (o==="ABCD") {
            btn.click();
            assert.equal($("order").value,e.neighbor);
            assert.equal($("full").textContent,e.after);
            btn.click();
            assert.equal($("order").value,o);
            assert.equal($("assignment").value,a);
          }
        }
        const items=[...$("verdicts").children];
        assert.equal(items.map(t=>t.firstChild.textContent).join(""),[...o].map(l=>a["ABCD".indexOf(l)]).join(""));
        assert.ok(items[o.indexOf("B")].classList.contains("conflict"));
        assert.equal($("permalink").hash,"#"+[k,m,f,a,o].join("-"));
        unique.add(id);
      }
      tests++;
    }
    assert.deepEqual(["minus","zero","plus"].map(t=>+$(t).textContent),signs);
    for (const [i,id] of ["low","even","high"].entries()){
      assert.equal($(id).disabled,signs[i]===0);
      if(signs[i]){
        $(id).click();
        assert.equal(Number($("gap").textContent.replace("−","-")),[Math.min(...diff),0,Math.max(...diff)][i]);
        if (i===1) assert.ok($("changes").textContent.startsWith(Math.max(...ties)+" new"));
      }
    }
    choose("assignment",options("assignment")[0]); choose("order","ABCD");
    for(const [key,target] of [["ArrowRight",1],["ArrowDown",25],["Home",24],["ArrowUp",0],["End",23],["PageDown",len-1],["ArrowRight",len-1]]) {
      $("matrix").dispatchEvent(new w.KeyboardEvent("keydown",{key,bubbles:true}));
      assert.equal(cells[target].getAttribute("aria-pressed"),"true");
    }
    assert.equal(d.querySelectorAll(".cell[aria-pressed=true]").length,1);
    assert.equal(d.querySelectorAll(".cell[tabindex='0']").length,1);
  }
  assert.equal(unique.size,complete?3456:192);
  console.log("Explorer passed for",unique.size,"unique paired panels and",tests,"display-set cells, shortcuts, keyboard focus and deep links.");
  sheet.window.close();
}

{
  const sheet=new JSDOM(read("docs/evidence.html"),{runScripts:"outside-only"});
  const w=sheet.window,d=w.document;
  const $=id=>d.getElementById(id);
  const change=(id,value)=>{ $(id).value=value;$(id).dispatchEvent(new w.Event("change")); };
  for(const el of d.querySelectorAll("script")){
    const src=el.getAttribute("src");
    assert.match(src,/^[a-z]+\.js$/);
    w.eval(read("docs/"+src));
  }
  const curve=new Map(csv("nest_curve").map(r=>[[r.source,r.selector,r.cap].join("/"),r]));
  const pairs=csv("nest_doubling");
  const policies=["lexical","recency","newest","prefix"];
  assert.equal($("chart").hidden,false);
  assert.equal(d.querySelectorAll("#lines path").length,3);
  assert.equal(d.querySelectorAll("iframe,embed,object,script:not([src])").length,0);
  change("extent","512");
  for (const source of ["pi","mono","excel"]){
    change("cohort",source);
    for(let cap=1;cap<=512;cap++){
      $("limit").value=cap;
      $("limit").dispatchEvent(new w.Event("input"));
      assert.equal(Number($("amount").value),cap);
      for(const [i,selector] of policies.entries()){
        const r=curve.get([source,selector,cap].join("/"));
        const numbers=[...$("current").rows[i].cells].slice(1).map(t=>t.textContent);
        assert.deepEqual(numbers,[r.latest,(r.messages/r.n).toFixed(2),(r.tokens/r.n).toFixed(1),String(r.n-r.any)]);
      }
    }
    for(const [j,cap] of [64,128,256].entries()){
      change("double",j);
      for(const [i,selector] of policies.entries()){
        const r=pairs.find(x=>x.source===source&&x.selector===selector&&+x.low===cap);
        const numbers=[...$("paired").rows[i].cells].slice(1).map(t=>t.textContent);
        assert.deepEqual(numbers,[r.gained_latest,r.lost_latest,r.lost_content,r.fewer]);
      }
    }
  }
  for(const b of d.querySelectorAll("[data-cap]")){
    b.click(); assert.equal(b.dataset.cap,$("limit").value);
  }
  console.log("Budget explorer passed for 6,144 cost and coverage cells, 36 paired comparisons and fixed-cap controls.");
  sheet.window.close();
}

{
  const page=new JSDOM(read("docs/roles.html"),{runScripts:"outside-only",url:"https://example.invalid/roles.html#excluded-text-8"});
  const w=page.window,d=w.document,el=id=>d.getElementById(id);
  for(const s of d.querySelectorAll("script")){
    const src=s.getAttribute("src"); assert.match(src,/^[a-z]+\.js$/); w.eval(read("docs/"+src));
  }
  const pct=x=>+x===0?"0%":x<.0001?"<0.01%":(100*x).toFixed(x<.01?2:1)+"%";
  const num=x=>(+x).toLocaleString("en-US");
  assert.equal(el("roleStudy").hidden,false);
  assert.equal(el("permalink").hash,"#excluded-text-8");
  assert.equal(d.querySelectorAll("iframe,embed,object,script:not([src])").length,0);
  const data=csv("role_budget");
  for(const r of data){
    for(const k of ["frame","anchor"]){el(k).value=r[k];el(k).dispatchEvent(new w.Event("change"));}
    const target=d.querySelector('[data-slot="'+r.slots+'"]'); target.click();
    assert.equal(el("share").textContent,pct(r.rate));
    assert.equal(el("session").textContent,pct(r.equal_session));
    assert.equal(el("span").textContent,pct(r.equal_span));
    assert.ok(el("meaning").textContent.startsWith(num(r.lost)+" of "+num(r.eligible)+" "));
    assert.ok(el("note").textContent.includes(+r.no_anchor ? num(r.no_anchor)+" points" : "Every decision"));
    assert.equal(el("permalink").hash,"#"+[r.frame,r.anchor,r.slots].join("-"));
    assert.equal(d.querySelectorAll("button[aria-pressed=true]").length,1);
    assert.equal(target.getAttribute("aria-pressed"),"true");
    assert.equal(d.querySelectorAll("#curves circle").length,27);
    const row=[...d.querySelectorAll("#details tr.active td")].map(td=>td.textContent);
    assert.deepEqual(row,[num(r.lost),pct(r.rate),pct(r.equal_session),pct(r.equal_span)]);
  }
  console.log("Role windows passed for",data.length,"selections with three weighting curves and excluded histories.");
  page.window.close();
}

{
  const page=new JSDOM(read("docs/feedback.html"),{runScripts:"outside-only",url:"https://example.invalid/feedback.html#excluded-text-2"});
  const win=page.window,doc=win.document,el=id=>doc.getElementById(id);
  for(const scr of doc.querySelectorAll("script")){
    const src=scr.getAttribute("src");assert.match(src,/^[a-z]+\.js$/);win.eval(read("docs/"+src));
  }
  assert.equal(el("permalink").hash,"#excluded-text-2");
  const horizons=csv("expiry_cost"),later=csv("expiry_later"),bound=csv("boundary_cost"),
        challenge=csv("boundary_challenge");
  const fmt=n=>(+n).toLocaleString("en-US"), pair=(a,b)=>fmt(a)+" / "+fmt(b);
  let n=0;
  for(const b of bound) {
    const relevant=r=>b.frame===r.frame && b.fallback===r.fallback;
    const tests=challenge.filter(relevant),configured=horizons.filter(relevant);
    const total=configured.find(r=>r.horizon==="all");
    for(const k of ["frame","fallback"]){el(k).value=b[k];el(k).dispatchEvent(new win.Event("change"));}
    for(const a of [...configured,b]){
      const h=a.horizon||"boundary",control=doc.querySelector('[data-age="'+h+'"]');
      control.click();
      const kept=h==="boundary"?a.later_preserved:later.find(r=>relevant(r)&&r.horizon===h&&r.age==="later").both;
      const outside=h==="boundary"?a.after_firsts:a.outside;
      assert.equal(el("pair").textContent,pair(kept,b.later_pairs));
      assert.equal(el("first").textContent,pair(b.pure_preserved,b.pure_first));
      assert.equal(el("exposure").textContent,pair(outside,total.no_target));
      assert.equal(el("texts").textContent,pair(a.both_text,total.two_available));
      assert.equal(el("latest").textContent,pair(a.latest_result,a.n));
      assert.equal(el("permalink").hash,"#"+[b.frame,b.fallback,h].join("-"));
      assert.equal(doc.querySelectorAll('button[aria-pressed="true"]').length,1);
      assert.equal(control.getAttribute("aria-pressed"),"true");
      assert.equal(doc.querySelectorAll("#geometry .spot").length,7);
      assert.equal(doc.querySelectorAll("#data tr").length,7);
      const row=[...doc.querySelectorAll("#data tr.active td")].map(z=>z.textContent);
      assert.deepEqual(row,[b.pure_preserved,kept,outside,a.both_text,a.latest_result].map(fmt));
      for(const field of ["n","lost"])assert.ok(el("limitation").textContent.includes(fmt(tests.reduce((s,d)=>s+Number(d[field]),0))));
      n++;
    }
  }
  assert.equal(n,28);
  console.log("Feedback figure passed all",n,"frame, fallback and priority settings.");
  page.window.close();
}

{
  const page=new JSDOM(read("docs/ranking.html"),{runScripts:"outside-only",url:"https://example.invalid/ranking.html#full-5-transfer-1"});
  const win=page.window,doc=win.document,el=id=>doc.getElementById(id);
  for (const scr of doc.querySelectorAll("script")){
    const src=scr.getAttribute("src");assert.match(src,/^[a-z]+\.js$/);win.eval(read("docs/"+src));
  }
  assert.equal(el("permalink").hash,"#full-5-transfer-1");
  el("reset").click();
  assert.equal(el("permalink").hash,"#error-1-clock-5");
  assert.ok(el("firstDiff").textContent.includes("includes zero"));
  assert.ok(el("priorDiff").textContent.includes("reverse"));
  const fmt=n=>Number(n).toLocaleString("en-US",{maximumFractionDigits:2});
  let tests=0;
  for (const key of ["prior","first"]){
    const prior=key==="prior",stem=prior?"forecast":"first",frame=prior?"all":"test";
    const records=csv(stem+"_rank").filter(r=>r.frame===frame);
    const sel=el(key+"Policy");
    for(const option of [...sel.options]){
      sel.value=option.value;sel.dispatchEvent(new win.Event("change"));
      for(const pct of ["1","5","10"]){
        const control=doc.querySelector('[data-sample="'+key+'"][data-percent="'+pct+'"]');
        control.click();
        assert.equal(control.getAttribute("aria-pressed"),"true");
        assert.equal(doc.querySelectorAll('button[aria-pressed="true"]').length,2);
        const expected=prior?[sel.value,"recent"]:["error",sel.value];
        const values=expected.map(v=>records.find(r=>r.percent===pct&&(r.reader||r.policy)===v));
        assert.equal(el(key+"Slots").textContent,fmt(values[0].slots)+" review positions");
        assert.equal(el(key+"Mean").textContent,fmt(values[0].mean));
        for(const [j,v] of values.entries()){
          const first=v.new_mean===undefined?v.mean:v.new_mean;
          assert.equal(el(key+"Count"+j).textContent,fmt(v.mean));
          const a=+el(key+"First"+j).getAttribute("width"),b=+el(key+"Repeat"+j).getAttribute("width");
          assert.ok(Math.abs(a-400*first/v.positive)<1e-6);
          assert.ok(Math.abs(a+b-400*v.mean/v.positive)<1e-6);
          assert.ok(el(key+"Detail"+j).textContent.includes(fmt(v.positive-v.mean)+" missed"));
          assert.ok(el(key+"Ties").textContent.includes(fmt(v.tied)));
        }
        const parts=el("permalink").hash.slice(1).split("-");
        assert.deepEqual(parts.slice(prior?0:2,prior?2:4),[option.value,pct]);
        tests++;
      }
    }
  }
  assert.equal(tests,51);
  console.log("Rankings and first signals passed",tests,"settings across the two panels.");
  page.window.close();
}

{
  const doc=new JSDOM(read("docs/changes.html"),{url:"https://example.invalid/changes.html#all-moves",runScripts:"outside-only"});
  const win=doc.window, d=win.document, get=id=>d.getElementById(id);
  for(const script of d.querySelectorAll("script")){
    const name=script.getAttribute("src");
    assert.match(name,/^[a-z]+\.js$/); win.eval(read("docs/"+name));
  }
  assert.equal(get("experiment").hidden,false);
  const maRows=[...d.querySelectorAll(".ma-row")];
  const fromCounts=["any","neighbor"].flatMap(edit=>csv("menu_bounds").filter(r=>r.edit===edit && r.project!=="pilot"));
  assert.equal(maRows.length,8);
  assert.equal(fromCounts.length,8);
  for (let i=0;i<8;i++){
    const row=maRows[i], ref=fromCounts[i];
    const label=(ref.project==="mono"?"Mono":"Excel")+" · "+(ref.reader==="phi"?"Phi Mini":"Qwen 1.5B");
    assert.equal(row.firstElementChild.textContent,label);
    const pct=k=>100*Number(ref[k])/Number(ref.display_pairs);
    const signed=x=>x<0?"−"+(-x).toFixed(2):"+"+x.toFixed(2);
    for(const [s,a,b] of [["only","gap_low","gap_high"],["pairs","paired_low","paired_high"],["observed","gap_paired","gap_paired"]]){
      const el=row.querySelector("svg g.totals-"+s+" line");
      const text=row.querySelector("strong .totals-"+s).textContent;
      const low=pct(a), high=pct(b);
      assert.equal(text,a===b?signed(low):signed(low)+" to "+signed(high));
      assert.ok(Math.abs((Number(el.getAttribute("x1"))/5-20)-low)<.000002);
      assert.ok(Math.abs((Number(el.getAttribute("x2"))/5-20)-high)<.000002);
      assert.equal(el.parentNode.classList.contains("open"),low<=0 && high>=0);
    }
  }
  console.log("Checked the three release levels against eight comparisons and 48 plotted endpoints.");
  assert.equal(get("edit").value,"moves");
  assert.equal(get("start").value,"all");
  const choose=(id,v)=>{get(id).value=v;get(id).dispatchEvent(new win.Event("change"));};
  const expected=new Map();
  for (const r of csv("variation_fractions").filter(r=>r.view==="full").concat(csv("adjacent_effects"))) {
    const tag=[r.family,r.part||"wide",r.project+"_"+r.reader].join("/");
    expected.set(tag,r);
  }
  let matches=0;
  for(const t of ["new","all","canonical"]){
    choose("start",t);
    for(const el of get("edit").options){
      if (el.disabled) { assert.equal(t+"-"+el.value,"canonical-wide"); continue; }
      const p=el.value; choose("edit",p);
      assert.equal(get("permalink").getAttribute("href"),"#"+t+"-"+p);
      for(const row of d.querySelectorAll(".comparison")){
        const r=expected.get(t+"/"+p+"/"+row.dataset.panel);
        const vals=[+(r.display_fraction||r.swap_fraction),+r.evidence_fraction];
        const gaps=[...row.querySelectorAll(".activeBar")];
        assert.equal(gaps.length,2);
        for (let j=0;j<2;j++){
          assert.ok(Math.abs(+gaps[j].getAttribute("width")-400*vals[j])<1e-6);
          assert.equal(row.querySelectorAll(".band b")[j].textContent,(100*vals[j]).toFixed(2)+"%");
        }
        assert.equal(row.querySelectorAll(".interval").length,r.lower9875?1:0);
        const delta=Number(row.querySelector(".difference b").textContent.replace("−","-").replace(" pp",""));
        assert.ok(Math.abs(delta-100*r.difference)<=.005001);
        assert.ok(Math.abs(+row.querySelector(".estimate").getAttribute("x1")-(150+300*r.difference))<1e-6);
        matches++;
      }
    }
  }
  assert.equal(matches,120);
  choose("start","new");choose("edit","wide");choose("start","canonical");
  assert.equal(get("edit").value,"any");
  assert.equal(get("permalink").getAttribute("href"),"#canonical-any");
  doc.window.close();
  console.log("Evidence and presentation figure passed 120 combinations and 10,368 paired row swaps.");
}

{
  const dom = new JSDOM(read("docs/signals.html"),{runScripts:"outside-only",url:"https://example.invalid/signals.html#share-10-tie"});
  const win=dom.window,d=win.document,get=id=>d.getElementById(id);
  for (const src of ["mixdata","signals"]) win.eval(read("docs/"+src+".js"));
  assert.equal(get("places").textContent,"1,568 places");
  assert.equal(get("history").textContent,get("ask").textContent);
  const mix=csv("mix_rank").filter(r=>r.frame==="test");
  for(const pct of ["1","5","10"]) {
    d.querySelector('[data-p="'+pct+'"]').click();
    assert.equal(d.querySelectorAll(".metric.values").length,5);
    for(const name of ["constant","operation","clock","error","ask"]){
      const el=d.querySelector(".metric."+(name==="error"?"history":name));
      ["any","action"].forEach((key,i)=>{
        const r=mix.find(z=>z.percent===pct && z.channel===key && z.reader===name);
        const line=el.querySelectorAll(".cell")[i];
        assert.ok(Math.abs(+line.querySelector("strong").textContent-(+r.mean))<.005001);
        assert.ok(Math.abs(+line.querySelector(".bar").getAttribute("width")-5*r.mean)<1e-6);
        assert.ok(+r.mean<=20);
        assert.ok(line.title.endsWith("possible range "+r.low+" to "+r.high));
      });
    }
  }
  for(let v=0;v<=500;v++){
    get("ratio").value=String(v);
    get("ratio").dispatchEvent(new win.Event("input"));
    const r=v/100;
    assert.ok(Math.abs(+get("history").textContent-(10+3*r))<.005001);
    assert.ok(Math.abs(+get("ask").textContent-(16+572*(3+r*21)/15470))<.005001);
    assert.equal(get("cursor").childElementCount,3);
    assert.equal(win.location.hash,"#share-10-"+r);
    assert.ok(get("weightreading").textContent.startsWith(r>404/147?"History":"Ask-first"));
  }
  d.querySelector('[data-w="tie"]').click();
  assert.equal(get("history").textContent,"18.24");
  assert.equal(get("ask").textContent,"18.24");
  assert.ok(get("weightreading").textContent.includes("same expected score"));
  assert.deepEqual([...d.querySelectorAll("#odds strong")].map(t=>t.textContent),["4.08%","8.48%","27.12%"]);
  win.close();
  console.log("First-signal decomposition passed all budgets, 501 weights, the exact crossing and tie odds.");
}

{
  const win=new JSDOM(read("docs/matching.html"),{runScripts:"outside-only",url:"https://local.invalid/matching.html#excel-phi-154"}).window;
  const d=win.document,get=id=>d.getElementById(id);
  for(const s of d.querySelectorAll("script")) win.eval(read("docs/"+s.getAttribute("src")));
  assert.equal(get("rank").textContent,"300");
  const set=(id,v,ev="change")=>{
    get(id).value=v;
    get(id).dispatchEvent(new win.Event(ev));
  };
  const fit=csv("paired_fit"),ranked=fit.slice().sort((a,b)=>Number(a.average)-Number(b.average)||a.index-b.index);
  const scopes=Object.keys(win.MATCHING.projects);
  let tests=0;
  for (const s of scopes) {
    const pre=s==="seven"?"paired_new_":"paired_";
    const schedules=csv(pre+"schedules").filter(x=>x.frame===s);
    const moments=csv(pre+"moments").filter(x=>x.frame===s && x.unit==="proposal");
    set("sample",s);
    for (const rd of ["phi","q1","average"]) {
      set("reader",rd);
      assert.equal(get("dots").querySelectorAll("circle").length,576);
      const rows=moments.filter(x=>rd==="average"||rd===x.reader);
      const expected=["single","random_four","balanced"].flatMap(design=>["independent","paired"].map(field=>{
        const rr=rows.filter(x=>x.design===design);
        return (100*Math.sqrt(rr.reduce((a,b)=>a+Number(b[field]),0)/rr.length)).toFixed(2);
      }));
      assert.deepEqual([...d.querySelectorAll(".trackrow b")].map(b=>b.textContent),expected);
      const rankedIds=rd==="phi" && s==="excel"?Array.from({length:576},(_,i)=>i+1):[1,2,53,124,260,300,500,575,576];
      for(const i of rankedIds) {
        set("pilotRank",String(i),"input");
        const row=ranked[i-1],id=+row.index,loss=Number(schedules[id][rd]);
        assert.equal(+get("which").textContent,id);
        assert.equal(+get("rank").textContent,1+schedules.filter(x=>Number(x[rd])<loss).length);
        assert.equal(get("loss").textContent,(100*Math.sqrt(loss)).toFixed(2));
        assert.equal(get("stateLink").hash,"#"+s+"-"+rd+"-"+String(id));
        const calls=[...d.querySelectorAll("#calls .call")];
        assert.equal(calls.length,4);
        for(let j=0;j<4;j++) {
          const assignment=["ABCD","BCDA","CDAB","DABC"][j];
          const options=[...calls[j].querySelectorAll(".token")];
          const meanings=Array.from(row["order"+(j+1)]);
          assert.equal(options.length,4);
          for(let k=0;k<4;k++) {
            assert.equal(options[k].querySelector("b").textContent,assignment["ABCD".indexOf(meanings[k])]);
            assert.equal(options[k].classList.contains("flag"),meanings[k]==="B");
          }
        }
        tests++;
      }
      get("local").click(); assert.equal(+get("rank").textContent,1);
      get("first").click(); assert.equal(+get("which").textContent,0);
      get("reset").click(); assert.equal(+get("which").textContent,154);
    }
  }
  assert.equal(d.querySelectorAll("script:not([src]),iframe,object,embed,style,[style]").length,0);
  console.log("Matched display comparison,",tests,"schedule views and all pilot mappings passed.");
  win.close();
}

{
  const u="https://local.invalid/capacity.html#excel-phi-neighbor-27";
  const win=new JSDOM(read("docs/capacity.html"),{runScripts:"outside-only",url:u}).window;
  const q=win.document;
  const get=id=>q.getElementById(id);
  for(const s of q.querySelectorAll("script[src]"))win.eval(read("docs/"+s.getAttribute("src")));
  const change=(id,v,event="change")=>{
    get(id).value=v;
    get(id).dispatchEvent(new win.Event(event));
  };
  assert.equal(get("listEvidence").textContent,"45.90%");
  assert.equal(get("listDisplay").textContent,"27.48%");
  assert.equal(get("alarmDisplay").textContent,"10.73%");
  const alarms=csv("readers_alarms");
  const scores=csv("capacity_curve").concat(csv("readers_curve")).filter(r=>r.family==="noncyclic");
  const fmt=f=>(100*f).toFixed(2)+"%";
  let tests=0;
  for(const sample of ["mono","pilot","excel"]){
    change("sample",sample);
    assert.equal(get("advance").hidden,sample==="pilot");
    for(const reader of ["q1","phi","q7","m7"]){
      change("reader",reader);
      const rows=scores.filter(r=>r.reader===reader&&r.frame===sample);
      assert.equal(+get("slots").max,rows.length);
      for(const edit of ["neighbor","presentation"]){
        change("edit",edit);
        const fixed=alarms.find(r=>r.reader===reader&&r.frame===sample);
        if(fixed){
          const expected=edit==="neighbor"?+fixed.adjacent/1440:+fixed.wide/(480*479);
          assert.equal(get("alarmDisplay").textContent,fmt(expected/+fixed.n));
          assert.equal(get("alarmEvidence").textContent,fmt(+fixed.evidence/480/+fixed.n));
        }
        for(const r of rows) {
          change("slots",r.slots,"input");
          const a=+r.evidence/480/+r.slots, b=+r[edit]/(edit==="neighbor"?1440:480*479)/+r.slots;
          assert.equal(get("listEvidence").textContent,fmt(a));
          assert.equal(get("listDisplay").textContent,fmt(b));
          assert.equal(get("eValue").textContent,fmt(a));
          assert.equal(get("dValue").textContent,fmt(b));
          assert.equal(win.location.hash,["#"+sample,reader,edit,r.slots].join("-"));
          assert.equal(get("share").hash,win.location.hash);
          assert.match(get("answer").textContent,/on average/);
          assert.doesNotMatch(q.body.textContent,/undefined|NaN|Infinity/);
          tests++;
        }
        get("reset").click();
        assert.equal(+get("slots").value,Math.ceil((rows.length+1)/5));
        assert.equal(get("marker").getAttribute("visibility"),"hidden");
      }
    }
  }
  assert.equal(tests,1944);
  assert.equal(q.querySelectorAll("script:not([src]),iframe,object,embed,style,[style]").length,0);
  console.log("All",tests,"display, evidence and quota states checked.");
  win.close();
}

{
  const page=new JSDOM(read("docs/tables.html"),{runScripts:"outside-only",url:"https://example.invalid/tables.html"});
  const {window:win}=page,d=win.document,get=id=>d.getElementById(id);
  const files=fs.readdirSync("results").filter(x=>x.endsWith(".csv")).sort();
  const items=[...d.querySelectorAll(".file")];
  assert.equal(files.length,items.length);
  assert.deepEqual(items.map(z=>z.querySelector(".name a").textContent).sort(),files);
  for (const file of files) {
    const name=file.slice(0,-4),row=get("table-"+name);
    const [h,...values]=read("results/"+file).trim().split(/\r?\n/);
    assert.deepEqual([...row.querySelectorAll("code")].map(z=>z.textContent),h.split(","));
    assert.equal(row.querySelector(".size").textContent.replace(/,/g,"").split(" ")[0],String(values.length));
    assert.ok(row.querySelector(".access a").href.endsWith("/results/"+file));
    assert.ok(fs.existsSync(row.querySelector(".program").textContent));
  }
  win.eval(read("docs/tables.js"));
  const visible=()=>[...d.querySelectorAll(".file:not([hidden])")];
  const search=t=>{get("term").value=t;get("term").dispatchEvent(new win.Event("input"));};
  assert.equal(visible().length,files.length);
  search("COMPLETED_replay.csv");
  assert.deepEqual(visible().map(z=>z.id),["table-completed_replay"]);
  get("area").value="chat";
  get("area").dispatchEvent(new win.Event("change"));
  assert.equal(visible().length,0);
  assert.equal(get("none").hidden,false);
  get("reset").click();
  assert.equal(d.activeElement.id,"term");
  search("paired_new_schedules.csv");
  assert.deepEqual(visible().map(z=>z.id),["table-paired_new_schedules"]);
  search("equal_project");
  assert.ok(visible().length>=2 && visible().includes(get("table-paired_new_effects")));
  assert.ok(visible().every(z=>z.textContent.includes("equal_project")));
  get("reset").click();
  assert.equal(visible().length,files.length);
  assert.equal(d.querySelectorAll("script:not([src]),iframe,object,embed,form").length,0);
  console.log("Verified all",files.length,"catalog entries, field names, links and filters.");
  win.close();
}

{
  const page=new JSDOM(read("docs/evaluations.html"),{runScripts:"outside-only",url:"https://example.invalid/evaluations.html#family=corrections&reader=q7&outcome=Joint+success"});
  const w=page.window, d=w.document, rows=[...d.querySelectorAll("tbody tr")];
  const control=k=>d.getElementById(k);
  const visible=()=>rows.filter(e=>!e.hidden);
  const select=(key,value)=>{
    const field=control(key);
    field.value=value;
    assert.equal(field.value,value);
    field.dispatchEvent(new w.Event("change"));
  };
  w.eval(read("docs/evaluations.js"));
  assert.equal(visible().length,4);
  for(const r of visible()) assert.equal(r.dataset.outcome,"Joint success");
  select("family","orders");
  assert.equal(visible().length,0);
  assert(control("total").textContent.startsWith("No measures"));
  control("clear").click();
  assert.equal(visible().length,rows.length);
  assert.equal(rows.length,read("EVALUATIONS.csv").trim().split(/\r?\n/).length-1);
  const unique=new Set();
  for(const r of rows){
    const [n,m]=r.querySelector(".fraction").textContent.replaceAll(",","").split("/").map(Number);
    const value=r.querySelector(".perc").firstChild.textContent;
    assert(Math.abs(parseFloat(value)-n/m*100)<=.00500001);
    const links=[...r.querySelectorAll("a")];
    assert.equal(links.length,3);
    for(const a of links) {
      const match=a.href.match(/^https:\/\/github.com\/chaoticcuriosity-io\/real-turns\/blob\/(?:main|[a-f0-9]{40})\/([^#]+)(?:#L(\d+))?$/);
      assert(match);
      assert(fs.existsSync(match[1]));
      if(match[2]){
        assert(!unique.has(a.href));unique.add(a.href);
        const record=read(match[1]), line=record.split(/\r?\n/)[+match[2]-1];
        const obj=JSON.parse(record);
        const found=obj.evaluation_results.filter(e=>line.includes(JSON.stringify(e.evaluation_name)));
        assert.equal(found.length,1);
        assert.equal(found[0].score_details.score,n/m);
        assert(!("detailed_evaluation_results" in obj));
        assert.equal(links[1].href,found[0].metric_config.additional_details.table);
        assert.equal(links[2].href,found[0].metric_config.additional_details.methods);
      }
    }
  }
  assert.equal(unique.size,rows.length);
  select("family","lists");select("frame","excel");select("reader","phi");select("outcome","Slot replaced");
  assert.deepEqual(visible().map(r=>r.querySelector(".perc").firstChild.textContent),["41.78%","27.48%","45.90%"]);
  assert(w.location.hash.includes("Slot+replaced"));
  console.log("Evaluation card checked",rows.length,"measures, filters and exact source lines.");
  w.close();
}

// Study 56. All published projections, labels, displays and tie limits.
{
  const page = new JSDOM(read("docs/bounds.html"),{
    runScripts:"outside-only",url:"https://example.invalid/bounds.html#transfer-mono-phi"});
  const v=page.window;
  const q=k=>v.document.getElementById(k);
  for(const item of v.document.scripts){
    const name=item.getAttribute("src");
    assert.match(name,/^(reviewdata|bounds)\.js$/);
    v.eval(read("docs/"+name));
  }
  assert.equal(q("panel").value,"mono-phi");
  assert.equal(q("needed").textContent,"164");
  const names=["yield_"];
  if(fs.existsSync("results/yield_extra_bounds.csv"))names.push("yield_extra_");
  const choices=names.flatMap(n=>csv(n+"bounds").filter(r=>r.order==="original"&&r.withheld==="0"));
  assert.equal(choices.length,q("panel").options.length);
  assert.equal(q("points").children.length,164);
  for(const sel of csv("complete_audit_requires")){
    const btn=v.document.querySelector('[data-target="'+sel.target+'"]');
    btn.click();
    assert.equal(btn.getAttribute("aria-pressed"),"true");
    assert.equal(q("needed").textContent,sel.n);
    assert.equal(q("closed").textContent,sel.closure);
    assert.equal(q("earlier").textContent,sel.extra);
    assert.equal(q("points").querySelectorAll(".on").length,+sel.n);
    for(const r of choices){
      const code=r.frame+"-"+r.reader;
      q("panel").value=code;
      q("panel").dispatchEvent(new v.Event("change"));
      assert.equal(q("permalink").hash,"#"+sel.target+"-"+code);
      assert.equal(v.location.hash,q("permalink").hash);
      const val=+r.lower / +r.displays;
      const expected=(val<0?"−":val>0?"+":"")+Math.abs(val).toFixed(3);
      assert.equal(q("minb").textContent,expected);
      assert.equal(q("minb").classList.contains("negative"),val<0);
      assert.ok(q("margin").textContent.includes(r.m+" more"));
      assert.ok(q("reverse").textContent.includes(r.reverse_limit+"/"+r.displays));
      assert.equal(q("range").getAttribute("d")==="",+r.allowance===0);
      assert.ok(!q("tip").getAttribute("d").includes("NaN"));
      const a=names.flatMap(n=>csv(n+"widths")).find(x=>x.reader===r.reader&&x.frame===r.frame);
      if(a.width_b&&+a.total_b)assert.ok(q("remaining").textContent.includes((100*a.width_b/a.total_b).toFixed(1)+"%"));
    }
  }
  v.location.hash="#unknown-test";
  v.dispatchEvent(new v.Event("hashchange"));
  assert.equal(q("needed").textContent,"51");
  assert.equal(q("panel").value,"excel-q1");
  v.close();
  console.log("Joint bounds, original review subsets and exact tie allowances passed.");
}

{
  const paired=new JSDOM(read("docs/paired.html"),{url:"https://test.invalid/paired.html#excel-q1-4-0",runScripts:"outside-only"});
  const win=paired.window;
  const node=id=>win.document.getElementById(id);
  win.eval(read("docs/paireddata.js"));
  win.eval(read("docs/paired.js"));
  const data=Array.from(win.PAIRED_MEASURES);
  const text=n=>Number(n.textContent.replaceAll(",",""));
  assert.equal(data.length,48*node("reader").options.length/2);
  assert.equal(node("headline").textContent,"+103.2%");
  const fits=new Map();
  for (const folder of ["adjustment_","adjustment_extra_"]) {
    if(!fs.existsSync("results/"+folder+"moments.csv"))continue;
    for(const r of csv(folder+"moments")) {
      fits.set([r.frame,r.reader,r.calls,r.fold,r.method].join("-"),r);
    }
  }
  assert.equal(fits.size,data.length*3);
  for(const r of data) {
    for(const k of ["frame","reader","calls","fold"])node(k).value=String(r[k]);
    node("fold").dispatchEvent(new win.Event("change"));
    assert.equal(win.location.hash,"#"+r.key);
    const panels=[...node("panels").children];
    assert.equal(panels.length,3);
    const maximum=Math.max(...Object.values(r.error).flatMap(z=>z.slice(0,3)));
    for (const [i,method] of ["raw","separate","joint"].entries()) {
      const z=r.error[method],raw=fits.get(r.key+"-"+method);
      const expect=[raw.full,raw.bm1,raw.change,2*raw.product].map(v=>+v*10000);
      for(let j=0;j<4;j++)assert.ok(Math.abs(z[j]-expect[j])<1e-7);
      for(let j=0;j<3;j++) {
        const box=panels[j].querySelector("."+method);
        assert.ok(Math.abs(text(box.querySelector("strong"))-z[j])<=0.005001);
        const width=+box.querySelector("rect").getAttribute("width");
        assert.ok(width>=0 && width<=100.0000001 && Math.abs(width*maximum/100-z[j])<1e-7);
      }
      const [sum,twice,remaining]=[...node("arithmetic").children[i].querySelectorAll("td")].map(text);
      assert.ok(Math.abs(sum-z[0]-z[1])<=0.005001 && Math.abs(twice-z[3])<=0.005001);
      assert.ok(Math.abs(sum-twice-remaining)<0.016);
      assert.ok(Math.abs(remaining-z[2])<=0.005001);
    }
    assert.ok(Math.abs(r.error.joint[2]-r.error.raw[2])<1e-7);
  }
  win.location.hash="#mono-phi-1-4";
  win.dispatchEvent(new win.Event("hashchange"));
  assert.deepEqual(["frame","reader","calls","fold"].map(k=>node(k).value),["mono","phi","1","4"]);
  win.location.hash="#unknown";
  win.dispatchEvent(new win.Event("hashchange"));
  assert.equal(node("frame").value,"mono");
  assert.equal(node("reader").value,"q1");
  paired.window.close();
  console.log("Verified all",data.length,"paired error panels against the published moments.");
}

{
  const browser=new JSDOM(read("docs/citations.html"),{runScripts:"outside-only",url:"https://example.invalid/citations.html#pi-rates"});
  const w=browser.window;
  const get=id=>w.document.getElementById(id);
  w.eval(read("docs/citationdata.js"));
  w.eval(read("docs/citations.js"));
  assert.equal(get("project").value,"pi");
  assert.equal(get("rates").getAttribute("aria-pressed"),"true");
  const returns=csv("binding_returns");
  const pairs=csv("binding_pairs");
  for (const k of ["pi","mono","excel","all"]) for (const mode of ["counts","rates"]) {
    get("project").value=k;
    get("project").dispatchEvent(new w.Event("change"));
    get(mode).click();
    assert.equal(get("explore").hidden,false);
    assert.equal(w.location.hash,"#"+k+"-"+mode);
    const inputs=csv("index_panels").filter(r=>r.frame==="long"&&(k==="all"||r.project===k));
    const effects=csv("index_effects");
    for(const q of ["previous","latest","governing"]){
      get("task").value=q;
      get("task").dispatchEvent(new w.Event("change"));
      assert.equal(w.location.hash,"#index-"+k+"-"+mode+"-"+q);
      assert.equal(get("index-project").value,k);
      assert.equal(get("index-units").value,mode);
      const rows=[...get("grid60").querySelectorAll("tbody tr")];
      const projects=k==="all"?["pi","mono","excel"]:[k];
      assert.equal(rows.length,2*projects.length);
      let passed=0;
      for(const [i,line] of rows.entries()){
        const p=projects[Math.floor(i/2)],reader=["q32","ll70"][i%2];
        const panels=inputs.filter(r=>r.project===p&&r.reader===reader&&r.question===q);
        const layout=q==="governing"?["original","labels"]:["original","wording","labels","both"];
        const ns=layout.map(key=>Number(panels.find(r=>r.layout===key).success));
        const n=Number(panels[0].n);
        const ref=effects.find(r=>r.project===p&&r.reader===reader&&r.question===q&&r.frame==="long"&&
                r.first===layout.at(-1)&&r.second==="original");
        const d=Number(ref.net);
        const expected=ns.map(x=>mode==="counts"?x+" / "+n:(x*100/n).toFixed(1)+"%");
        expected.push((d>0?"+":"")+(d*100/n).toFixed(1));
        assert.deepEqual([...line.querySelectorAll("td b")].map(b=>b.textContent),expected);
        assert.deepEqual([...line.querySelectorAll("rect:not(.track)")].map(x=>Number(x.getAttribute("width"))),ns);
        assert.equal(line.querySelector("td:last-child span").textContent,ref.passed==="1"?"Met":"Missed");
        passed+=Number(ref.passed);
      }
      assert.ok(get("standard").textContent.includes(passed+" of "+rows.length));
    }
    ["q32","ll70"].forEach((m,j)=>{
      function total(source,question,fields,out) {
        const z=source.filter(r=>r.mode==="enum" && (r.project===k || k==="all") && r.reader===m &&
          r.question===question && Object.keys(fields).every(key=>r[key]===fields[key]));
        assert.equal(z.length,k==="all"?3:1);
        assert.ok(z.every(r=>r[out]!=="" && r.invalid==="0"));
        return z.reduce((s,r)=>s+Number(r[out]),0);
      }
      const value=(q,key,choice="original")=>total(returns,q,{assignment:choice},key);
      const previous=f=>total(pairs,"previous",{pair:"joint"},f);
      const n=previous("n");
      const changed=previous("changes"), wrong=previous("stable_wrong");
      const expected=[
        [value("latest","correct"),value("previous","correct")],
        [n-wrong-changed,changed,wrong],
        ["other_message","citation_status","noncitations"].map(f=>total(pairs,"governing",{pair:"joint"},f))
      ];
      for (let i=0;i<3;i++) {
        const card=get(["positions","stability","authority"][i]).querySelectorAll("article")[j];
        const texts=[...card.querySelectorAll("b")].map(x=>x.textContent);
        assert.deepEqual(texts,expected[i].map(v=>mode==="counts"?v+" / "+n:(v*100/n).toFixed(1)+"%"));
        const widths=[...card.querySelectorAll("svg rect:not(.track)")].map(r=>Number(r.getAttribute("width")));
        assert.deepEqual(widths,expected[i]);
      }
      assert.equal(w.citationCounts[k][j][3],value("previous","correct","both"));
      assert.equal(w.citationCounts[k][j][7],total(pairs,"previous",{pair:"repeat"},"changes"));
    });
  }
  w.location.hash="#unrecognized";
  w.dispatchEvent(new w.Event("hashchange"));
  assert.equal(get("project").value,"all");
  assert.equal(get("counts").getAttribute("aria-pressed"),"true");
  browser.window.close();
  console.log("Verified known-position, stable-error and governing comparisons in every view.");
}

// Study 62. Derive checks from published tables, including every control state.
{
  const browser=new JSDOM(read("docs/cutoffs.html"),{
    url:"https://example.invalid/real-turns/cutoffs.html",runScripts:"outside-only"});
  const win=browser.window;
  const get=s=>win.document.getElementById(s);
  for(const f of ["cutoffdata","firstcut"]) win.eval(read("docs/"+f+".js"));
  const op=csv("cutoff_operating").filter(r=>r.frame==="test");
  const frontier=csv("cutoff_frontier");
  const rot=csv("rotation_policy");
  const pairs=csv("rotation_pairs");
  function n(x){return Number(x).toLocaleString("en-US",{maximumFractionDigits:1});}
  function select(id,value){
    get(id).value=value;
    get(id).dispatchEvent(new win.Event("change"));
  }
  function check(mode,option){
    const range=mode==="rotation",retro=mode==="hindsight";
    assert.equal(get(mode).getAttribute("aria-pressed"),"true");
    assert.equal(get("cutcontrols").hidden,retro);
    assert.equal(get("targetcontrols").hidden,!retro);
    assert.equal(get("explorer").hidden,false);
    assert.equal(win.location.hash,"#"+mode+"-"+option);
    assert.equal(get("viewlink").getAttribute("href"),win.location.hash);
    assert.equal(win.document.querySelectorAll(".comparison").length,4);
    for(const key of ["clock","full","recent","error"]){
      const cut=key==="clock"||option==="own"?key:"full";
      const stat=retro?frontier.find(r=>r.view===key&&r.target===option):
        (range?rot:op).find(r=>r.view===key&&r.cut===cut);
      assert.ok(stat);
      const item=get("view-"+key);
      for(const label of ["flags","markers"]){
        const flag=label==="flags",k=flag?"flags":"hits",size=flag?15682:40;
        const box=item.querySelector("."+label),val=box.querySelector(".val");
        const text=val.firstChild.textContent;
        const value=Number(stat[range?k+"_median":flag?"flags":"captured"]);
        const expected=n(value)+(flag&&!range?" · "+(100*value/size).toFixed(2).replace(/\.00$/,"")+"%":"");
        assert.equal(text,expected);
        assert.ok(box.getAttribute("aria-label").includes(n(value)));
        if(range){
          const low=Number(stat[k+"_min"]),high=Number(stat[k+"_max"]);
          assert.equal(val.querySelector("small").textContent,n(low)+"–"+n(high));
          assert.equal(Number(box.querySelector(".line").getAttribute("x1")),1000*value/size);
          assert.equal(Number(box.querySelector(".span").getAttribute("x")),1000*low/size);
          assert.equal(Number(box.querySelector(".span").getAttribute("width")),1000*(high-low)/size);
        }else{
          assert.equal(val.querySelector("small").textContent,flag?n(stat.bypassed)+" left out":stat.missed+" missed");
          assert.equal(Number(box.querySelector(".observed").getAttribute("width")),1000*value/size);
        }
      }
    }
    if(range){
      for(const v of ["recent","error"]){
        const c=option==="own"?v:"full";
        const r=pairs.find(p=>p.view===v&&p.cut===c&&p.baseline==="full");
        for(const [k,x] of Object.entries(win.thresholdFigure.differences[v+"_"+c]))assert.equal(Number(r[k]),x);
      }
    }
    if(retro){
      const data=frontier.filter(t=>t.target===option);
      const count=x=>Number(data.find(t=>t.view===x).flags);
      assert.ok(get("summary").textContent.includes(n(count("recent")-count("full"))+" more"));
    }
  }
  for(const mode of ["advance","rotation"]){
    get(mode).click();
    for(const cut of ["shared","own"]){select("cut",cut);check(mode,cut);}
  }
  get("hindsight").click();
  for(const g of ["20","32","36","38","39","40"]){select("goal",g);check("hindsight",g);}
  for(const state of ["advance-own","rotation-shared","hindsight-39"]){
    win.location.hash=state;
    win.dispatchEvent(new win.Event("hashchange"));
    check(...state.split("-"));
  }
  win.location.hash="#hindsight-41";
  win.dispatchEvent(new win.Event("hashchange"));
  assert.equal(get("advance").getAttribute("aria-pressed"),"true");
  assert.equal(get("cut").value,"shared");
  win.close();
  console.log("Checked all 10 threshold views, ranges, plotted values, deep links and fallbacks.");
}

// Every question stays readable with scripting disabled. Checked values refer to aggregate cells.
{
  const d=new JSDOM(read("docs/studies.html"),{runScripts:"outside-only",url:"https://example.invalid/studies.html#study-02"});
  const win=d.window, doc=win.document, get=id=>doc.getElementById(id);
  const items=[...doc.querySelectorAll("main article")];
  const visible=()=>items.filter(x=>!x.hidden);
  const csvLines=read("FINDINGS.csv").trim().split(/\r?\n/);
  assert.equal(items.length,csvLines.length-1);
  assert.equal(visible().length,items.length);
  assert.ok(get("refine").hidden);
  for(const [i,item] of items.entries()){
    const key=item.id.slice(6);
    assert.ok(csvLines[i+1].startsWith(key+","));
    assert.ok(item.querySelector(".result").textContent.trim().length>24);
    assert.ok(item.querySelector(".limit").textContent.trim().length>20);
    const detail=item.querySelector("details");
    assert.equal(!!detail,item.dataset.status!=="pending");
    if(detail){
      assert.ok(fs.existsSync(detail.querySelector("a").textContent));
      assert.ok(detail.querySelector("summary").textContent.includes("Checked value"));
    }
  }
  win.eval(read("docs/studies.js"));
  assert.ok(!get("refine").hidden);
  const change=(id,value)=>{
    get(id).value=value;
    get(id).dispatchEvent(new win.Event(id==="search"?"input":"change"));
  };
  for(const topic of [...get("topic").options]){
    change("topic",topic.value);
    for(const status of [...get("status").options]){
      change("status",status.value);
      const expected=items.filter(article=>(!topic.value||article.parentNode.id===topic.value)&&
        (!status.value||article.dataset.status===status.value));
      assert.deepEqual(visible().map(x=>x.id),expected.map(x=>x.id));
      for (const a of doc.querySelectorAll("#topics a")) {
        const target=get(a.getAttribute("href").slice(1));
        assert.equal(a.hidden,target.hidden);
        assert.equal(!target.hidden,expected.some(x=>x.parentNode===target));
      }
    }
  }
  get("reset").click();
  assert.equal(visible().length,items.length);
  change("search","  02b  ");
  assert.deepEqual(visible().map(x=>x.id),["study-02B"]);
  change("search","bm25 correction");
  assert.ok(visible().length>0);
  change("search","<img src=x>");
  assert.equal(visible().length,0);
  assert.equal(doc.querySelectorAll("article img").length,0);
  assert.ok(get("matches").textContent.includes("No questions"));
  win.location.hash="#study-41";
  win.dispatchEvent(new win.Event("hashchange"));
  assert.equal(visible().length,items.length);
  assert.ok(!get("study-41").hidden);
  const additions=[...get("addition").options].map(opt=>opt.value);
  const sources=[...get("source").options].map(opt=>opt.value);
  assert.equal(sources.length,30);
  assert.equal(additions.length,10);
  let linked=0;
  const bySource=new Map(sources.map(id=>[id,items.filter(r=>!id||r.dataset.sources.split(" ").includes(id))]));
  for(const item of items){
    const parents=[...item.querySelectorAll(".lineage a")];
    const ids=parents.map(a=>a.hash);
    assert.ok(additions.includes(item.dataset.addition));
    assert.equal(ids.length,new Set(ids).size);
    assert.equal(parents.length===0,item.id==="study-01");
    assert.ok(item.dataset.sources.split(" ").every(k=>k&&sources.includes(k)));
    for(const a of parents){
      const parent=get(a.hash.slice(1));
      assert.ok(parent&&parent!==item&&parent.matches("article"));
      assert.ok(a.getAttribute("aria-label").includes(parent.querySelector("h3").textContent));
      linked++;
    }
  }
  for(const src of sources){
    assert.ok(bySource.get(src).length>0);
    change("source",src);
    for(const key of additions){
      change("addition",key);
      const expected=bySource.get(src).filter(r=>!key||r.dataset.addition===key);
      assert.deepEqual(visible().map(x=>x.id),expected.map(x=>x.id));
    }
  }
  get("reset").click();
  change("addition","transfer");
  assert.deepEqual(visible().map(x=>x.id).sort(),["study-02","study-40B","study-52"]);
  change("source","mono");
  assert.deepEqual(visible().map(x=>x.id),["study-02","study-52"]);
  change("search","02");
  assert.deepEqual(visible().map(x=>x.id),["study-02"]);
  assert.ok(get("study-01A").hidden);
  const path=get("study-02").querySelector('.lineage a[href="#study-01A"]');
  path.addEventListener("click",e=>e.preventDefault());
  path.click();
  assert.ok(!get("study-01A").hidden);
  assert.equal(visible().length,items.length);
  assert.equal(linked,186);
  console.log("Checked",linked,"study links and",sources.length*additions.length,"source and contribution filters.");
  win.close();
  console.log("Checked",items.length,"questions, aggregate links, filter combinations and direct navigation.");
}

{
  const d=new JSDOM(read("docs/agreement.html"),{runScripts:"outside-only",url:"https://example.invalid/agreement.html#earlier-single"});
  const win=d.window, doc=win.document, get=id=>doc.getElementById(id);
  win.eval(read("docs/agreementdata.js"));
  win.eval(read("docs/agreement.js"));
  const count=csv("unsupported_counts"), diff=csv("unsupported_contrasts"), always=csv("unsupported_persistence");
  const num=x=>Number(x.replace("−","-").replace(/ pp.*$/,"").replace("%",""));
  function check(view,design){
    const panels=[...doc.querySelectorAll(".sample")];
    assert.equal(panels.length,3);
    assert.equal(get("design").value,design);
    assert.equal(get(view).getAttribute("aria-pressed"),"true");
    assert.equal(doc.querySelectorAll("button[aria-pressed=true]").length,1);
    for(const [i,frame] of ["direction","other","structure"].entries()){
      const pick=r=>r.frame===frame&&r.view===view&&r.design===design;
      const z=diff.find(pick), panel=panels[i], odds=panel.querySelector(".contrast");
      assert.ok(Math.abs(num(odds.firstChild.nodeValue)-Number(z.gap_pp))<=.00501);
      const limits=panel.querySelector(".ci");
      if(z.lower){
        assert.ok(limits);
        const [lo,hi]=limits.textContent.split(" to ").map(num);
        assert.ok(Math.abs(lo-Number(z.lower))<=.00501&&Math.abs(hi-Number(z.upper))<=.00501);
      }else assert.equal(limits,null);
      const exact=doc.querySelectorAll(".countblock")[i];
      if(view==="earlier"){
        const f=always.find(pick);
        assert.ok(exact.textContent.includes("in "+f.always_same+" of "+f.n+" conversations."));
      }
      for(const [j,policy] of ["shared","independent"].entries()){
        const r=count.find(x=>pick(x)&&x.policy===policy), block=panel.querySelectorAll(".measure")[j];
        const total=Number(r.total);
        const values=[Number(r.same_definite),Number(r.opposite),total-r.same_definite-r.opposite-r.both_withhold,Number(r.both_withhold)];
        assert.ok(Math.abs(num(block.querySelector(".rate").textContent)-values[0]*100/total)<.00501);
        const rects=block.querySelectorAll("rect");
        assert.equal(rects.length,4);
        let start=0;
        for(const [k,rect] of [...rects].entries()){
          assert.ok(Math.abs(Number(rect.getAttribute("x"))-start)<1e-8);
          const width=1000*values[k]/total;
          assert.ok(Math.abs(Number(rect.getAttribute("width"))-width)<1e-8);
          assert.ok(rect.textContent.includes(values[k].toLocaleString("en-US")+" / "+total.toLocaleString("en-US")));
          start+=width;
        }
        assert.ok(Math.abs(start-1000)<1e-8);
        assert.ok(exact.querySelectorAll("p")[j].textContent.includes(total.toLocaleString("en-US")+" pairings"));
      }
    }
  }
  for(const view of ["earlier","latest","full"]){
    get(view).click();
    for(const design of ["single","alphabetical","cyclic","balanced"]){
      get("design").value=design;
      get("design").dispatchEvent(new win.Event("change"));
      check(view,design);
    }
  }
  for(const id of ["earlier-alphabetical","full-single","bad-link"]){
    win.location.hash="#"+id;
    win.dispatchEvent(new win.Event("hashchange"));
    check(...(id==="bad-link"?["earlier","single"]:id.split("-")));
  }
  win.close();
  console.log("Checked 288 agreement chart segments across 36 comparisons, grouped intervals, counts and deep links.");
}

{
  const doc=new JSDOM(read("docs/error.html"),{runScripts:"outside-only",url:"https://example.invalid/error.html#mono-q1-both-50-10"});
  const win=doc.window;
  win.eval(read("docs/errordata.js"));
  win.eval(read("docs/error.js"));
  const elem=id=>win.document.getElementById(id);
  const text=id=>elem(id).textContent;
  const value=(id,v,ev="change")=>{
    elem(id).value=v;
    elem(id).dispatchEvent(new win.Event(ev));
  };
  assert.equal(elem("link").hash,"#mono-q1-both-50-10");
  assert.equal(elem("checks").rows.length,4);
  const pct=(x,total)=>(x/total*100).toFixed(2)+"%";
  const chat=csv("floor_chat");
  Array.from(elem("checks").rows).forEach((r,i)=>{
    const raw=chat[i];
    assert.deepEqual(Array.from(r.cells).slice(1).map(td=>td.textContent),
      ["minimum","known_count","errors"].map(k=>pct(raw[k],raw.total)));
  });
  let configs=0;
  for(const suffix of elem("reader").options.length===4 ? ["","extra_"]:[""]){
    const rows=csv("floor_"+suffix+"coverage");
    for(const r of rows){
      value("project",r.project);
      value("reader",r.reader);
      value("view",r.view);
      elem("coverage").querySelector('[data-level="'+r.coverage+'"]').click();
      assert.equal(text("answer"),pct(r.minimum,r.total));
      assert.ok(text("interpret").includes(r.assessable+" of "+r.n));
      assert.ok(text("detail").replaceAll(",","").includes(r.minimum+" unavoidable mistakes in "+r.total));
      assert.equal(elem("curve").querySelectorAll(".point").length,4);
      assert.equal(elem("curve").querySelectorAll(".ring").length,1);
      assert.equal(elem("curve").querySelector(".bound").getAttribute("points").split(" ").length,+r.n);
      assert.ok(elem("counts").href.endsWith("floor_"+suffix+"coverage.csv"));
      for(const level of [0,10,Math.floor(100*r.minimum/r.total),Math.ceil(100*r.minimum/r.total),50]){
        value("tolerance",level,"input");
        assert.equal(text("test"),100*r.minimum>level*r.total?"Target ruled out":"Target still possible");
        assert.equal(elem("link").hash,"#"+[r.project,r.reader,r.view,r.coverage,level].join("-"));
      }
      configs++;
    }
  }
  win.history.replaceState(null,"","#bad-link");
  win.dispatchEvent(new win.HashChangeEvent("hashchange"));
  assert.equal(elem("link").hash,"#excel-q1-full-80-10");
  win.close();
  console.log("Checked "+configs+" conditional error minima, changing tolerances and the measured reply rows.");
}

{
  const browser=new JSDOM(read("docs/timing.html"),{url:"https://example.invalid/timing.html#recent-full-1", runScripts:"outside-only"});
  const win=browser.window,doc=win.document,here=id=>doc.getElementById(id);
  for(const f of ["timingdata","timing"])win.eval(read("docs/"+f+".js"));
  assert.equal(here("policy").value,"recent-full");
  const targets=csv("timing_locations"),exposure=csv("timing_exposure"),caps=csv("timing_cutoffs");
  const keys=r=>[r.view,r.cutoff,r.pct].join("-");
  const cols=["by_marker","on_marker","first_on_marker"];
  let n=0;
  for(const option of here("policy").options){
    here("policy").value=option.value;
    here("policy").dispatchEvent(new win.Event("change"));
    for(const b of doc.querySelectorAll("button[data-cap]")){
      b.click();
      n++;
      const id=option.value+"-"+b.dataset.cap;
      assert.equal(here("current").hash,"#"+id);
      assert.equal(win.location.hash,"#"+id);
      assert.equal(doc.querySelectorAll("button[aria-pressed=true]").length,1);
      assert.equal(b.getAttribute("aria-pressed"),"true");
      const r=targets.find(r=>keys(r)===id),x=exposure.find(r=>keys(r)===id);
      const c=caps.find(k=>k.view===r.cutoff&&k.pct===r.pct);
      const fmt=v=>(+v).toLocaleString("en-US");
      assert.ok(here("volume").textContent.includes(fmt(c.flagged)+" of "+fmt(c.cap)));
      assert.equal(here("proposals").textContent,fmt(r.flagged)+" / 15,682");
      assert.equal(here("unmarked").textContent,r.unmarked_reached+" / 529");
      assert.ok(here("control").textContent.includes(Number(x.unmarked_reached).toFixed(2)));
      assert.ok(here("difference").textContent.startsWith(r.earlier_only+" of 40"));
      assert.ok(here("difference").textContent.includes((x.by_marker-x.on_marker).toFixed(2)));
      const rows=[...doc.querySelectorAll(".series")];
      assert.equal(rows.length,3);
      rows.forEach((row,i)=>{
        const k=cols[i];
        if(r[k]===""){
          assert.equal(k,"first_on_marker");
          assert.equal(row.querySelector(".actual"),null);
          assert.ok(row.classList.contains("withheld"));
        }else assert.equal(+row.querySelector(".actual").getAttribute("width"),Number(r[k])*10);
        assert.equal(+row.querySelector(".benchmark").getAttribute("x1"),Number(x[k])*10);
        assert.equal(row.querySelector(".observed").textContent,"Observed "+(r[k]===""?"Withheld":r[k]+" / 40"));
        assert.equal(row.querySelector(".reference").textContent,"Equal placement "+Number(x[k]).toFixed(2));
      });
    }
  }
  assert.equal(n,24);
  for(const k of ["#invalid","#constructor","#__proto__"]){
    win.location.hash=k;
    win.dispatchEvent(new win.Event("hashchange"));
    assert.equal(here("current").hash,"#full-full-5");
  }
  browser.window.close();
  console.log("Verified all 24 alarm timing comparisons against calibration, exposure and location tables.");
}

{
  const browser=new JSDOM(read("docs/wording.html"),{url:"https://example.invalid/wording.html#excel-ll70-scope",runScripts:"outside-only"});
  const win=browser.window, here=id=>win.document.getElementById(id);
  for (const f of ["wordingdata","wording"]) win.eval(read("docs/"+f+".js"));
  const changes=csv("wording_sensitivity"), responses=csv("wording_answers"), effects=csv("wording_effect");
  const val=x=>x===""?"—":x;
  const number=(x,n)=>(+x<0?"−":+x>0?"+":"")+(Math.abs(+x)*100/n).toFixed(1);
  assert.equal(here("permalink").hash,"#excel-ll70-scope");
  assert.equal(here("display").hidden,false);
  let n=0;
  for (const frame of ["pilot","mono","excel"]) for (const reader of ["q32","ll70"]) for (const view of ["latest","scope","bm1"]) {
    for (const [key,v] of Object.entries({project:frame,reader,view})) here(key).value=v;
    here("view").dispatchEvent(new win.Event("change"));
    const match=x=>x.frame===frame && x.reader===reader;
    const key=[frame,reader,view].join("-");
    assert.equal(here("permalink").hash,"#"+key);
    assert.equal(win.location.hash,"#"+key);
    const cards=[...here("rows").querySelectorAll(".response")], tables=[...here("breakdown").querySelectorAll("tbody")];
    for (const [i,mode] of ["enum","free","interaction"].entries()) {
      const effect=effects.find(x=>match(x) && x.mode===mode && x.view===view);
      const line=(i===2?here("interaction"):cards[i].querySelector(".difference")).textContent;
      for (const x of [effect.least,effect.most]) assert.ok(line.includes(x===""?"withheld":number(x,effect.n)));
      if (i===2) continue;
      for (const [j,request] of ["original","explicit"].entries()) {
        const same=x=>match(x) && x.mode===mode && x.request===request;
        const row=changes.find(x=>same(x) && x.view===view);
        const strip=cards[i].querySelector("."+request);
        assert.equal(strip.querySelector("b").textContent,row.confirmed===""?"—":row.confirmed+" / "+row.n);
        assert.equal(strip.querySelector(".track").classList.contains("hidden-data"),row.confirmed==="");
        if (row.confirmed!=="") assert.ok(Math.abs(parseFloat(strip.querySelector(".track span").style.width)-100*row.confirmed/row.n)<1e-6);
        assert.ok(strip.nextElementSibling.textContent.startsWith(row.valid+" complete"));
        for (const [k,evidence] of ["full",view].entries()) {
          const ans=responses.find(x=>same(x) && x.view===evidence);
          const cells=tables[i].rows[j*2+k].cells;
          assert.equal(cells[2].textContent,val(ans.C0));
          assert.equal(cells[3].textContent,val(ans.invalid0));
        }
        n++;
      }
    }
  }
  assert.equal(n,72);
  for(const h of ["#not-a-view","#constructor","#__proto__"]) {
    win.location.hash=h;
    win.dispatchEvent(new win.Event("hashchange"));
    assert.equal(here("permalink").hash,"#mono-q32-bm1");
  }
  win.close();
  console.log("Verified 72 repeatable changes, 54 effect ranges and first-attempt counts for 18 project, reader and message settings.");
}

{
  const leadBrowser=new JSDOM(read("docs/index.html"));
  const d=leadBrowser.window.document;
  const panel=csv("transfer_primary").find(r=>r.project==="excel"&&r.reader==="q1");
  const pair=[...d.querySelectorAll(".order-result")];
  assert.equal(pair.length,2);
  for (const [i,part] of ["low","high"].entries()) {
    const tile=pair[i], matrix=tile.querySelector("svg");
    const [width,height]=matrix.getAttribute("viewBox").split(" ").slice(2).map(Number);
    const dx=Number(matrix.querySelector("pattern").getAttribute("width"));
    const dy=Number(matrix.querySelector("pattern").getAttribute("height"));
    const n=width*height/(dx*dy);
    assert.equal(+panel.n,n);
    assert.equal(tile.querySelector(".order-letters").textContent,panel[part+"_order"]);
    assert.equal(tile.querySelector("strong").textContent,"B");
    assert.equal(matrix.querySelector("rect").getAttribute("fill"),"url(#"+matrix.querySelector("pattern").id+")");
    const solid=matrix.querySelector("pattern circle").getAttribute("fill")==="#ad4320";
    const alarms=solid?n:[...matrix.children].filter(x=>x.tagName==="circle"&&x.getAttribute("fill")==="#ad4320").length;
    assert.equal(alarms,+panel[part+"_flags"]);
    assert.equal(tile.querySelector(".hero-total").textContent,alarms+" / "+n);
  }
  const swaps=csv("adjacent_effects").filter(r=>r.primary==="1");
  const quota=csv("capacity_summary").filter(r=>r.family==="noncyclic"&&r.edit==="neighbor"&&r.frame!=="pilot");
  assert.equal(swaps.length,4);
  assert.equal(quota.length,4);
  const text=d.querySelector(".decision-pair").textContent;
  assert.equal(swaps.filter(r=>+r.lower9875<=0&&+r.upper9875>=0).length,2);
  assert.ok(swaps.every(r=>+r.difference>0));
  assert.ok(text.includes((100*Math.min(...swaps.map(r=>+r.difference))).toFixed(2)+" percentage points"));
  assert.ok(quota.every(r=>+r.gap<0 && +r.slots===Math.ceil(+r.n/5)));
  const less=quota.map(r=>-r.gap*100);
  assert.ok(text.includes(Math.min(...less).toFixed(2)+" to "+Math.max(...less).toFixed(2)+" percentage points"));
  assert.ok([...d.querySelectorAll("details")].every(t=>t.firstElementChild.tagName==="SUMMARY"));
  leadBrowser.window.close();
  console.log("Verified the two dot totals and all four contrasts at a fixed threshold and fixed capacity.");
}

{
  const pairs=csv("requests_joint").filter(r=>r.subset==="all");
  const effects=csv("requests_effects").filter(r=>r.mode!=="interaction");
  const page=new JSDOM(read("docs/corrections.html"),{runScripts:"outside-only",url:"https://example.invalid/corrections.html#direction-ll70-enum"});
  const ctx=page.window, d=ctx.document, node=id=>d.getElementById(id);
  for(const s of d.querySelectorAll("script")){
    const f=s.getAttribute("src"); assert.match(f,/^[a-z]+\.js$/);
    ctx.eval(read("docs/"+f));
  }
  assert.equal(node("reader").value,"ll70");
  assert.ok(node("uncertainty").textContent.includes("includes zero"));
  assert.equal(effects.length,12);
  assert.equal(Object.keys(ctx.corrections).length,12);
  for(const r of effects){
    const tag=["frame","reader","mode"], id=tag.map(k=>r[k]).join("-");
    for(const k of tag)node(k).value=r[k];
    node("mode").dispatchEvent(new ctx.Event("change"));
    assert.equal(ctx.location.hash,"#"+id);
    assert.ok(node("pin").href.endsWith("#"+id));
    const rows=["original","explicit"].map(t=>pairs.find(x=>x.request===t&&tag.every(k=>r[k]===x[k])));
    assert.ok(rows.every(v=>v.n===r.n));
    for(const key of ["strict","generous","unsupported"]){
      const bars=[...node(key).querySelectorAll("meter")],hidden=!rows[0][key];
      assert.equal(node(key).classList.contains("missing"),hidden);
      if(hidden){
        assert.equal(bars.length,0);
        assert.ok(node(key).textContent.includes("Withheld"));
        continue;
      }
      assert.equal(bars.length,2);
      for(const [j,bar] of bars.entries()){
        assert.equal(bar.max,+r.n); assert.equal(bar.value,+rows[j][key]);
        assert.ok(bar.getAttribute("aria-valuetext").endsWith("out of "+r.n));
      }
      const net=+rows[1][key]-Number(rows[0][key]);
      assert.equal(node(key).querySelector(".difference").firstChild.textContent, net<0?"−"+Math.abs(net):net>0?"+"+net:"0");
    }
    const message=node("uncertainty").textContent;
    assert.equal(message.includes("97.5%"),r.lower!=="");
    if(r.lower)assert.equal(message.includes("includes zero"),+r.lower<=0&&+r.upper>=0);
    assert.doesNotMatch(d.body.textContent,/NaN|Infinity|undefined|[^\w]null[^\w]/);
  }
  ctx.location.hash="#unknown";
  ctx.dispatchEvent(new ctx.Event("hashchange"));
  assert.equal(node("frame").value,"direction");
  assert.equal(node("reader").value,"q32");
  assert.equal(node("mode").value,"enum");
  page.window.close();
  console.log("Verified every paired count, net change, interval state and withheld correction panel.");
}

{
  const pairs=csv("positions_pairs").filter(r=>r.interface==="balanced"&&r.second==="uniform");
  const quota=csv("positions_quota").filter(r=>r.order==="ascending");
  const lists=csv("positions_lists").filter(r=>r.order==="ascending");
  const page=new JSDOM(read("docs/turns.html"),{runScripts:"outside-only",url:"https://example.invalid/turns.html#latest-larger-50"});
  const ctx=page.window, d=ctx.document, node=id=>d.getElementById(id);
  for(const s of d.querySelectorAll("script")){
    const file=s.getAttribute("src"); assert.match(file,/^[a-z]+\.js$/);
    ctx.eval(read("docs/"+file));
  }
  assert.equal(node("policy").value,"latest");
  assert.equal(node("cohort").value,"larger");
  assert.equal(node("budget").value,"50");
  const small=["q1","phi"], large=["q7","m7"], panels=["mono","excel"];
  const combinations={main:panels.flatMap(f=>small.map(m=>[f,m])),larger:panels.flatMap(f=>large.map(m=>[f,m])),
    pilot:[...small,...large].map(m=>["pi",m])};
  const fmt=n=>(n<0?"−":n>0?"+":"")+Math.abs(n*100).toFixed(2);
  const seen=new Set();
  for(const sel of ["bm1","latest","scope","longest"])
    for(const b of ["10","20","50"])for(const [c,ids] of Object.entries(combinations)){
      node("policy").value=sel;node("cohort").value=c;node("budget").value=b;
      node("budget").dispatchEvent(new ctx.Event("change"));
      assert.equal(ctx.location.hash,"#"+[sel,c,b].join("-"));
      assert.ok(node("pin").href.endsWith(ctx.location.hash));
      assert.equal(node("graph").children.length,4);assert.equal(node("breakdown").children.length,4);
      let n=0,k=0;
      for(const [i,[p,m]] of ids.entries()){
        const u=x=>x.project===p&&x.reader===m;
        const q=quota.find(x=>u(x)&&x.budget===b);
        const a=pairs.find(x=>u(x)&&x.first===sel);
        const l=lists.find(x=>u(x)&&x.view===sel&&x.budget===b);
        const key=[sel,b,p,m].join("-");seen.add(key);
        const source=ctx.turnMeasures[key];
        assert.equal(source.uniform,+q.uniform);assert.equal(source.replaced,+l.replaced);
        assert.equal(source.first_tv,+a.first_tv);assert.equal(source.second_tv,+a.second_tv);
        assert.equal(source.n,+a.n);assert.equal(source.groups,+a.groups);
        assert.equal(source.minimum,+q.minimum);assert.equal(source.maximum,+q.maximum);
        const panel=node("graph").children[i];
        const bars=[...panel.querySelectorAll(".mark")];
        assert.equal(bars[0].querySelector("strong").textContent,fmt(+a.change));
        assert.equal(bars[1].querySelector("strong").textContent,fmt(+l.delta_share));
        for(const v of bars){
          const r=v.querySelector("rect:nth-of-type(2)");
          const x=+r.getAttribute("x"),width=+r.getAttribute("width");
          assert.ok(x>=-1e-7&&x+width<=400.0000001);
          assert.ok(Math.min(Math.abs(x-200),Math.abs(x+width-200))<1e-7);
        }
        const detail=node("breakdown").children[i].textContent;
        assert.equal(detail.includes("98.75%"),!!a.lower);
        assert.ok(detail.includes((+q.uniform).toFixed(4)));
        if(+a.change<0)n++;
        if(l.direction==="lower")k++;
      }
      assert.ok(node("summary").textContent.includes(n+" of 4 comparisons"));
      assert.ok(node("summary").textContent.includes(k+" of 4."));
      assert.doesNotMatch(d.body.textContent,/NaN|Infinity|undefined|[^\w]null[^\w]/);
    }
  assert.equal(seen.size,144);
  assert.equal(Object.keys(ctx.turnMeasures).length,144);
  ctx.location.hash="#off-menu";
  ctx.dispatchEvent(new ctx.Event("hashchange"));
  assert.equal(node("policy").value,"bm1");
  assert.equal(node("cohort").value,"main");
  assert.equal(node("budget").value,"20");
  page.window.close();
  console.log("Verified all 144 single-message score and shortlist comparisons against the released counts.");
}

// The first query, the first applicable query and the earlier positive screen have different targets.
{
  const panel = new JSDOM(read("docs/paths.html"), {runScripts:"outside-only",url:"https://reader.invalid/paths.html#mono-before_bundle"});
  const win = panel.window, d=win.document, by=id=>d.getElementById(id);
  const contents=id=>by(id).textContent;
  const choose=(id,value)=>{
    by(id).value=value;
    by(id).dispatchEvent(new win.Event("change"));
  };
  const get=(t,filter)=>csv(t).find(r=>Object.entries(filter).every(([k,v])=>r[k]===v));
  const links=[...d.querySelectorAll("[id]")].map(el=>el.id);
  assert.equal(links.length,new Set(links).size);
  assert.ok(!d.querySelector("script:not([src]),iframe,object,embed"));
  for (const code of d.querySelectorAll("script")){
    const src=code.getAttribute("src");
    assert.ok(["pathsdata.js","paths.js"].includes(src));
    win.eval(read("docs/"+src));
  }
  assert.ok(!by("panel").hidden);
  assert.equal(contents("windows"),"25");
  assert.equal(contents("first"),"Withheld");
  assert.equal(contents("censored"),"159");assert.equal(contents("absent"),"90");assert.equal(contents("shown"),"164");
  assert.equal(contents("updates"),"19");assert.equal(contents("nominated"),"10");assert.equal(contents("unresolved"),"10");
  for(const project of ["excel","mono"]){
    for(const frame of ["all","before_bundle"]){
      choose("project",project);choose("frame",frame);
      const cover=get("sequence_coverage",{project,frame});
      const r=get("sequence_retention",{project,frame});
      const current="#"+project+"-"+frame;
      assert.equal(by("pin").getAttribute("href"),current);
      assert.equal(win.location.hash,current);
      assert.equal(contents("windows"),r.windows);
      assert.equal(contents("groups"),r.groups);
      assert.equal(contents("actions"),cover.opportunities);
      assert.equal(contents("multiple"),cover.multiple);
      for(const id of ["low","high"]){
        assert.equal(contents(id),(id==="low"?r.lower:r.upper)+" / "+r.windows);
      }
      const exact=r.release==="exact";
      const first=frame==="all";
      assert.equal(by("point").hidden,!first);
      assert.equal(by("dot").hidden,!first);
      assert.equal(contents("first"),first?get("wording_selection",{frame:project}).bm_latest+" / "+r.windows:"Withheld");
      assert.equal(by("split").hidden,!exact);
      assert.equal(contents("kind"),exact?"Exact range":"Outer limits");
      const groups=[...by("composition").querySelectorAll("b")].map(el=>Number(el.textContent));
      assert.deepEqual(groups,exact?[46,32,18,39]:[]);
      assert.ok(Math.abs(parseFloat(by("range").style.left)-100*r.lower/r.windows)<1e-6);
      assert.ok(Math.abs(parseFloat(by("range").style.width)-100*(r.upper-r.lower)/r.windows)<1e-6);
      if(!exact)assert.equal(contents("variation"),"");
      const change=get("sequence_disagreement",{project,frame});
      const original=get("review_pair_limits",{project});
      const span=(a,b)=>a+" to "+b+" of "+cover.windows;
      assert.equal(change.release,"outward");
      assert.equal(contents("alarm-limits"),span(change.lower,change.upper));
      assert.equal(contents("alarm-first"),first?span(original.changes_low,original.changes_high):"Withheld on this subset");
      assert.ok(contents("alarm-note").includes(Number(change.lower)?"at least "+change.lower+" windows":"no strictly positive lower bound"));
    }
  }
  assert.equal(d.querySelectorAll("#display-audit .op-row").length,4);
  assert.equal(by("op-window").checked,true);
  for(const node of d.querySelectorAll(".op-row")){
    const {project,measure}=node.dataset;
    const entry=get("occurrence_windows",{project,measure});
    assert.equal(entry.detail,"exact");
    const pct=f=>(+entry[f]*100).toFixed(1)+"%";
    assert.equal(node.querySelector(".op-name .op-win").textContent,entry.low+" of "+entry.windows+" windows");
    assert.equal(node.querySelector(".op-name .op-grp").textContent,entry.groups+" linked groups");
    assert.equal(node.querySelector(".op-win.op-value b").textContent,pct("fraction"));
    assert.equal(node.querySelector(".op-win.op-value span").textContent,pct("low95")+"–"+pct("high95"));
    assert.equal(node.querySelector(".op-grp.op-value b").textContent,pct("equal_groups"));
    for(const [k,tag,attr,move] of [["fraction","circle","cx",0],["low95","line","x1",0],
            ["high95","line","x2",0],["equal_groups","rect","x",8]]){
      const position=Number(node.querySelector("svg "+tag).getAttribute(attr))+move;
      assert.ok(Math.abs(position-(20+720*entry[k]))<0.0001);
    }
  }
  const xt=get("occurrence_totals",{project:"excel"});
  assert.ok(contents("display-audit").includes(xt.calls+" eligible calls became "+xt.displays+" distinct displays"));
  panel.window.close();
  console.log("Checked first-action flow, nomination counts, suppression, four candidate ranges and display recurrence.");
}

// The public setup sheet must not direct a reviewer to feedback or published results.
{
  const guide = new JSDOM(read("docs/reviewer.html")).window.document;
  assert.equal(guide.documentElement.lang, "en");
  assert.equal(guide.querySelectorAll("main").length, 1);
  assert.equal(guide.querySelectorAll("script,object,iframe,img,link,form,embed,[src],[onclick]").length, 0);
  assert.deepEqual(Array.from(guide.querySelectorAll("a[href]"),a=>a.getAttribute("href")), ["#setup","review-kit.zip"]);
  assert.ok(guide.querySelector("a[download]") && guide.querySelector("#setup"));
  const content=guide.body.textContent;
  for(const word of ["Clearly unrelated","Mixed scope","Insufficient evidence","Exclude for privacy",
      "Next unfinished","Export","Resume","private/relevance_tool.html","python -I -B -S prepare.py --prepare"]){
    assert.ok(content.includes(word),word);
  }
  assert.doesNotMatch(content,/\b(?:BM25|Mistral|Qwen|Phi|Llama|alarm|detector)\b|\d+%|\b(?:413|164|678)\b/i);
  assert.ok(!content.includes("payload=") && !content.includes("__PRIVATE_"));
  assert.equal(read("docs/index.html").includes('href="reviewer.html"'),true);
  console.log("Checked reviewer instructions and separation from model results.");
}

// The plotted limits and markers use different denominators.
{
  const view = new JSDOM(read("docs/visibility.html"), {runScripts:"outside-only",url:"https://local.invalid/visibility.html#alarm-50"});
  const ww=view.window, dd=ww.document;
  const $=sel=>dd.querySelector(sel);
  for(const el of dd.querySelectorAll("script"))ww.eval(read("docs/"+el.getAttribute("src")));
  function select(id, value){
    $("#"+id).value=value;
    $("#"+id).dispatchEvent(new ww.Event("change"));
  }
  const alarms=csv("frame_alarm_limits"), retention=csv("frame_latest_limits");
  function examine(rate){
    const active=rate?alarms.filter(r=>Number(r.cutoff_pct)===rate):retention;
    assert.equal(active.length,4);
    assert.equal($("#cutlabel").hidden,!rate);
    assert.equal(ww.location.hash,rate?"#alarm-"+rate:"#retention");
    assert.equal($("#pin").hash,ww.location.hash);
    assert.equal(dd.querySelectorAll(".comparison").length,active.length);
    for(const r of active){
      const el=$("[data-subject='"+r.project+"-"+(r.reader||r.view)+"']");
      const parse=v=>parseFloat(v.replace("−","-").replace("%",""));
      const text=sel=>el.querySelector(sel).textContent;
      const count=Number(r.net_shown??r.retained_shown);
      const marker=count/Number(r.shown);
      const ends=["lower","upper"].map(k=>Number(r[k+(rate?"_net":"")])/Number(r.observed));
      const numbers=text(".ends").split(" to ").map(parse);
      assert.equal(numbers.length,2);
      const near=(a,b,t)=>assert.ok(Math.abs(a-b)<t,[a,b]);
      near(parse(text(".point")),100*marker,.05001);
      const pos=x=>(rate?1+49*(x+1):1+98*x);
      near(parse(el.querySelector("circle").getAttribute("cx")),pos(marker),1e-8);
      for(let j=0;j<2;j++){
        near(numbers[j],100*ends[j],.05001);
        near(parse(el.querySelector(".band").getAttribute("x"+(j+1))),pos(ends[j]),1e-8);
      }
      assert.equal(el.classList.contains("guarantee"),ends[0]>(rate?0:.5));
    }
  }
  examine(50);
  for(const cutoff of [25,75]){select("cut",String(cutoff));examine(cutoff);}
  select("measure","retention");examine(0);
  select("measure","alarm");examine(75);
  ww.close();
  console.log("Verified all 16 visibility ranges, points and denominators.");
}

// Study 63. Inspect every proportion and source total for shared and crossed forms.
{
  const browser=new JSDOM(read("docs/screening.html"),{runScripts:"outside-only",url:"https://example.invalid/screening.html#excel-alpha"});
  const w=browser.window;
  const get=k=>w.document.getElementById(k);
  w.eval(read("docs/screeningdata.js"));
  w.eval(read("docs/screening.js"));
  assert.equal(get("sample").value,"excel");
  assert.equal(get("forms").value,"alpha");
  const cells=csv("joint_screen_counts").filter(r=>r.population==="all");
  const accepted=csv("joint_screen_nominations").filter(r=>r.panel==="all");
  const shifts=csv("joint_screen_contrasts").filter(r=>r.population==="all");
  for(const p of ["pi","mono","excel"])for(const d of ["grid","alpha"]){
    get("sample").value=p;
    get("sample").dispatchEvent(new w.Event("change"));
    get("forms").value=d;
    get("forms").dispatchEvent(new w.Event("change"));
    assert.equal(w.location.hash,"#"+p+"-"+d);
    const select=r=>r.project===p&&r.design===d;
    const effect=shifts.find(select);
    const line=get("contrast");
    const x=Number(effect.gap_pp);
    const rounded=s=>Number(s.replace("−","-").split(" ")[0]);
    assert.ok(Math.abs(rounded(line.querySelector("b").textContent)-x)<=0.0050001);
    if (p==="pi") assert.match(line.textContent,/Descriptive comparison/);
    else assert.equal(line.textContent.includes("Met the rule"),d==="grid"?50*Number(effect.numerator)>=Number(effect.denominator):Number(effect.numerator)>0);
    assert.equal(line.textContent.includes("98.75% interval"),effect.lower!=="");
    for(const [j,policy] of ["shared","independent"].entries()){
      const counts=cells.find(r=>select(r)&&r.policy===policy);
      const nom=accepted.find(r=>select(r)&&r.policy===policy);
      const m=["both","only_q","only_m","neither"].map(k=>Number(counts[k]));
      const rate=v=>(v*100/Number(counts.total)).toFixed(2)+"%";
      const table=get(policy);
      assert.deepEqual([...table.querySelectorAll("td")].map(el=>el.textContent),m.map(rate));
      assert.deepEqual([...table.querySelectorAll(".agree")].map(el=>el.textContent),[m[0],m[3]].map(rate));
      assert.ok(table.querySelector(".total").textContent.includes(rate(Number(counts.agree))));
      assert.deepEqual([...get("exact").querySelectorAll("td:nth-child("+(j+2)+")")].map(el=>Number(el.textContent.replaceAll(",",""))),
        [...m,Number(counts.total),Number(nom.accepted)]);
      assert.ok(get("majority").textContent.includes((Number(nom.accepted)/Number(nom.pairs)).toFixed(2)));
    }
  }
  w.location.hash="#unknown";
  w.dispatchEvent(new w.Event("hashchange"));
  assert.equal(get("sample").value,"mono");
  assert.equal(get("forms").value,"grid");
  browser.window.close();
  console.log("Verified cross-model vote pairing in all six project and form views.");
}

// Study 73. Recover every ordering, sign, value and plotted endpoint.
{
  const browser=new JSDOM(read("docs/states.html"),{runScripts:"outside-only",url:"https://example.invalid/states.html#final-balanced-phi-aligned"});
  const w=browser.window;
  const get=id=>w.document.getElementById(id);
  w.eval(read("docs/statedata.js"));
  w.eval(read("docs/states.js"));
  const set=(id,v)=>{
    get(id).value=v;
    get(id).dispatchEvent(new w.Event("change"));
  };
  assert.deepEqual(["measure","lettering","reader","comparison"].map(k=>get(k).value),["final","balanced","phi","aligned"]);
  const published=csv("state_differences");
  const earlier=csv("transfer_primary");
  const rows=csv("state_criteria");
  const meanings=["Consistent","Explicit conflict","Insufficient evidence","Outside scope"];
  const labels=["0–10%",">10–25%",">25 to <50%","50 to <75%","75 to <90%","90–100%"];
  const bands=["0_10","10_25","25_50","50_75","75_90","90_100"];
  const coord=(x,limit)=>7+13*(1+x/limit);
  for(const {measure:m,lettering:l,decision,role} of rows){
    set("measure",m);
    set("lettering",l);
    const ref=published.filter(r=>r.measure===m&&r.lettering===l);
    assert.equal(ref.length,4);
    assert.equal(get("status").textContent.startsWith("Primary test."),role==="primary");
    assert.ok(get("status").textContent.includes({
      description:"favor description order",mixed:"Neither factor",control_missed:"control failed",letters:"favor printed letter order"
    }[decision]));
    const step=ref[0].unit==="pp"?5:0.25;
    const cap=Math.max(step,Math.ceil(Math.max(...ref.flatMap(a=>
      ["aligned","crossed"].flatMap(k=>["","_low","_high"].map(h=>Math.abs(Number(a[k+h]))))))/step)*step);
    for(const [j,group] of ["aligned","crossed"].entries()){
      const block=get("chart").querySelector("."+group);
      assert.equal(block.querySelector(".ticks span:last-child").textContent,"+"+cap);
      const lines=block.querySelectorAll(".mark:not(.legend)");
      assert.equal(lines.length,4);
      for(const [i,line] of [...lines].entries()){
        const a=ref.find(r=>r.reader===["q1","q1","phi","phi"][i]&&r.project===(i%2?"excel":"mono"));
        const c=(e,k)=>Number(line.querySelector(e).getAttribute(k));
        const val=Number(a[group]),lo=Number(a[group+"_low"]),hi=Number(a[group+"_high"]);
        for (const [x,y] of [[c("circle","cx"),val],[c(".interval","x1"),lo],[c(".interval","x2"),hi]]) {
          assert.ok(Number.isFinite(x)&&Math.abs(x-coord(y,cap))<1e-7);
        }
        const dec=a.unit==="pp"?2:3;
        assert.equal(line.querySelector(".value").textContent.replace("−","-"),
            (val>0?"+":"")+val.toFixed(dec));
        assert.equal(line.querySelector(".share").textContent,labels[bands.indexOf(a[group+"_band"])]);
        const exact=get("data").querySelectorAll("p")[j*4+i].textContent.replaceAll("−","-");
        for(const suffix of ["","_low","_high","_equal"])assert.ok(exact.includes(Number(a[group+suffix]).toFixed(8)));
      }
    }
    for(const k of ["q1","phi"])for(const d of ["aligned","crossed"]){
      set("reader",k);
      set("comparison",d);
      assert.equal(w.location.hash,["#"+m,l,k,d].join("-"));
      const orders=earlier.find(r=>r.reader===k&&r.project==="mono");
      const pair=[orders.low_order,orders.high_order];
      for(const [j,t] of [...get("menus").querySelectorAll("ol")].entries()){
        const words=pair[d==="crossed"?1-j:j];
        assert.equal([...t.querySelectorAll("b")].map(el=>el.textContent).join(""),pair[j]);
        assert.deepEqual([...t.querySelectorAll("span")].map(el=>el.textContent),[...words].map(a=>meanings[a.charCodeAt(0)-65]));
        assert.equal(t.querySelector(".conflict b").textContent,pair[j][words.indexOf("B")]);
      }
    }
  }
  w.location.hash="#invalid";
  w.dispatchEvent(new w.Event("hashchange"));
  assert.deepEqual(["measure","lettering","reader","comparison"].map(k=>get(k).value),["half","original","q1","crossed"]);
  browser.window.close();
  console.log("Verified 48 monitor views, plotted intervals and letter mappings.");
}
