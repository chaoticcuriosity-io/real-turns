// Run only the checked-in template's JS. Data enters as a Base64 value via a separate variable.
const fs = require("node:fs");
const {JSDOM} = require("jsdom");
function check(value, what){ if (!value) throw new Error(what); }
const tidy=s=>s.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n");
const template=tidy(fs.readFileSync("audit.html","utf8"));
check(!/innerHTML|outerHTML|fetch\(|sendBeacon|localStorage|sessionStorage|document\.write|eval\(|https?:/i.test(template),"unsafe markup");
const evidence=process.argv.includes("--evidence");
const census=process.argv.includes("--transitions");
const routes=census ? JSON.parse(fs.readFileSync("private/alarm_transitions/blind_packet.json","utf8")).packets :
  evidence ? JSON.parse(fs.readFileSync("private/phase2/evidence_audit.json","utf8")).packets :
  process.argv.includes("--lists") ? JSON.parse(fs.readFileSync("private/phase2/review_lists.json","utf8")).packets : null;
const kinds=census ? ["transition"] : evidence ? ["evidence"] : routes ? ["priority","addendum"] : ["tool","text"];
for(const kind of kinds){
  const name=routes ? "private/"+kind+"_tool.html" : "private/audit_"+kind+".html";
  if(routes&&!Object.keys(routes[kind].records).length){check(!fs.existsSync(name),"unexpected packet");continue;}
  const page=tidy(fs.readFileSync(name,"utf8"));
  const b64=page.match(/const payload="([a-zA-Z0-9+\/=]+)";/)[1];
  const blank=routes ? template.replace("private-audit-","private-"+kind+"-") : template;
  check(page===blank.replace("__PRIVATE_B64__",b64),"unexpected markup");
  const packet=JSON.parse(Buffer.from(b64,"base64").toString("utf8"));
  if(census)check(packet.records.length===41,"census size");
  if(routes){
    const manifest=routes[kind];
    check(packet.kind==="tool"&&packet.manifest===manifest.manifest,"packet linkage");
    const ids=new Set(packet.records.map(r=>r.id));
    check(ids.size===packet.records.length&&Object.keys(manifest.records).length===ids.size&&Object.keys(manifest.records).every(i=>ids.has(i)),"review keys");
  }
  const dom=new JSDOM(blank,{runScripts:"outside-only"});
  const w=dom.window,d=w.document,$=id=>d.getElementById(id);
  w.TextDecoder=TextDecoder;
  w.Element.prototype.scrollIntoView=()=>{};
  w.payloadForTest=b64;
  w.eval(d.querySelector("script").textContent.replace('"__PRIVATE_B64__"',"window.payloadForTest")+
    "\nwindow.testHooks={renderAction,renderHistory,reviews,valid};");
  const h=w.testHooks;
  check(!$("work").hidden&&$("previous").disabled&&$("export").disabled,"entry gate");
  let states=new Set();
  for(let i=0;i<packet.records.length;i++){
    const r=packet.records[i];states.add(r.state);
    check($("inspect").hidden&&$("stage").hidden&&!$("proposal").textContent,"prospective blinding");
    check($("change").value===""&&$("scope").value===""&&!$("change").disabled,"blank decisions");
    check(d.querySelectorAll("article").length===r.history.length,"wrong history");
    check([...d.querySelectorAll("article pre")].every((n,j)=>n.textContent===r.history[j]&&!n.children.length),"inert words");
    check(!d.querySelector("a,iframe,img,object,form,link,article input"),"unexpected elements");
    check(Object.keys(r).sort().join(",")==="action,history,id,state","judge metadata in packet");
    $("reveal").click();
    check($("inspect").hidden&&!!$("alert").textContent&&!h.reviews.size,"gate bypass");
    // Test rendering without any human decisions or simulated answers.
    h.renderAction(r);
    check(!$("inspect").hidden&&!$("proposal").children.length,"inert proposal");
    check($("visible").hidden===(r.state!=="shown"),"action missingness");
    if(r.state==="shown")check(r.action===$("proposal").textContent,"wrong proposal");
    else check(r.action===null,"missing data fabricated");
    h.renderHistory(r,{},r.state==="shown",false);
    check(d.querySelectorAll("article input").length===(r.state==="shown"?2*r.history.length:0),"control count");
    check(!d.querySelector("article input:checked"),"preselected evidence");
    check(!h.valid(r,{}),"empty record accepted");
    if(i+1<packet.records.length)$("next").click();
  }
  check($("next").disabled&&$("export").disabled&&h.reviews.size===0,"unexpected judgments");
  check(states.has("shown")&&(routes?states.size===1:states.has("absent")&&(kind==="text"||states.has("censored"))),"test support");
  console.log("Blinded "+kind+" review",packet.records.length,"real records, no judgments");
  dom.window.close();
}
if (!census) {
const summary=tidy(fs.readFileSync("private/transfer_review.html","utf8"));
check(!summary.includes("The first three")&&!summary.includes("20-minute walkthrough"),"retained-case sample description");
check(summary.includes("private-transfer-review.json"),"separate export");
check(summary.includes('data-guide="transfer"')&&!summary.includes('data-guide="pilot"'),"disable pilot guidance on the transfer set");
const retained=JSON.parse(Buffer.from(summary.match(/const data="([A-Za-z0-9+/=]+)"/)[1],"base64").toString("utf8"));
check(retained.length===15&&retained.every(r=>r.arms.length===6&&r.outcome),"missing transfer linkage");
console.log("Selected review",retained.length,"records checked");
}
