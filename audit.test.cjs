// Run only the checked-in template's JS. Data enters as a Base64 value via a separate variable.
const fs = require("node:fs");
const {JSDOM} = require("jsdom");
function check(value, what){ if (!value) throw new Error(what); }
const tidy=s=>s.replace(/^\uFEFF/,"").replace(/\r\n/g,"\n");
const template=tidy(fs.readFileSync("audit.html","utf8"));
check(!/innerHTML|outerHTML|fetch\(|sendBeacon|localStorage|sessionStorage|document\.write|eval\(|https?:/i.test(template),"unsafe markup");
for(const kind of ["tool","text"]){
  const page=tidy(fs.readFileSync("private/audit_"+kind+".html","utf8"));
  const b64=page.match(/const payload="([a-zA-Z0-9+\/=]+)";/)[1];
  check(page===template.replace("__PRIVATE_B64__",b64),"unexpected markup");
  const packet=JSON.parse(Buffer.from(b64,"base64").toString("utf8"));
  const dom=new JSDOM(template,{runScripts:"outside-only"});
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
  check(states.has("shown")&&states.has("absent")&&(kind==="text"||states.has("censored")),"test support");
  console.log("Blinded "+kind+" review",packet.records.length,"real records, no judgments");
  dom.window.close();
}
const summary=tidy(fs.readFileSync("private/transfer_review.html","utf8"));
check(!summary.includes("The first three")&&!summary.includes("20-minute walkthrough"),"retained-case sample description");
check(summary.includes("private-transfer-review.json"),"separate export");
const retained=JSON.parse(Buffer.from(summary.match(/const data="([A-Za-z0-9+/=]+)"/)[1],"base64").toString("utf8"));
check(retained.length===15&&retained.every(r=>r.arms.length===6&&r.outcome),"missing transfer linkage");
console.log("Selected review",retained.length,"records checked");
