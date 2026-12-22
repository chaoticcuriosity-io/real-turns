// Real-record, structural audit only. No approval or exclusion is entered.
const fs=require("node:fs");
const {JSDOM}=require("jsdom");
function read(path){return fs.readFileSync(path,"utf8").replace(/^\uFEFF/,"").replace(/\r\n/g,"\n");}
function ok(value){if(!value)throw new Error("Chronology structure or blinding mismatch");}
function check(mode,kind,total,firstWave,expectedGated,meta){
const marker="if(records.length){";
const blank=read("audit.html").replace("private-audit-","private-"+mode+"-")
  .replace(marker,read("chronology.js")+"\n"+marker);
ok(!/innerHTML|outerHTML|fetch\(|sendBeacon|localStorage|sessionStorage|document\.write|eval\(|https?:/i.test(blank));
const file=read("private/"+mode+"_"+kind+".html");
const data=file.match(/const payload="([a-zA-Z0-9+\/=]+)";/)[1];
ok(file===blank.replace("__PRIVATE_B64__",data));
const packet=JSON.parse(Buffer.from(data,"base64").toString("utf8"));
const source=JSON.parse(read("private/"+meta+".json"));
ok(packet.kind===kind&&packet.manifest===source.manifest&&packet.records.length===total);
const dom=new JSDOM(blank,{runScripts:"outside-only"});
const w=dom.window,d=w.document,$=id=>d.getElementById(id);
w.TextDecoder=TextDecoder;
w.Element.prototype.scrollIntoView=()=>{};
w.safePayload=data;
w.eval(d.querySelector("script").textContent.replace('"__PRIVATE_B64__"',"window.safePayload")+
  "\nwindow.viewStatus={reviews,render,needs,orderedRatings};");
let hidden=0;
const h=w.viewStatus;
for(let i=0;i<total;i++){
  const r=packet.records[i];
  ok(Object.keys(r).sort().join(",")==="action,history,id,state"&&["shown","censored","absent"].includes(r.state));
  ok((r.state==="shown")===!!r.action&&r.state===source.records[r.id].state);
  ok(source.keys[i]===r.id&&source.records[r.id]&&packet.requires[i].every(j=>j<i));
  ok(packet.overlaps[i].includes(i)&&packet.overlaps[i].every(j=>packet.overlaps[j].includes(i)));
  ok(packet.requires[i].every(j=>packet.overlaps[i].includes(j)));
  $("jump").value=String(i);$("jump").dispatchEvent(new w.Event("change"));
  ok(!$("proposal").textContent&&$("inspect").hidden&&$("stage").hidden);
  ok(!$("change").value&&!$("scope").value&&$("export").disabled&&!h.reviews.size);
  const gated=!!packet.requires[i].length;
  if(i<firstWave)ok(!gated);
  ok(gated===!!h.needs(i).length&&$("reveal").hidden===gated&&$("change").disabled===gated);
  if(gated){
    hidden++;
    ok(!$("history").textContent&&$("privacy").disabled);
  }else{
    const turns=[...d.querySelectorAll("article pre")];
    ok(turns.length===r.history.length&&turns.every((p,j)=>!p.children.length&&p.textContent===r.history[j]));
    $("reveal").click();
    ok(!!$("alert").textContent&&$("inspect").hidden);
  }
  ok(!d.querySelector("a,img,iframe,object,form,link,article input"));
}
ok(h.orderedRatings(h.reviews)&&!h.reviews.size&&$("export").disabled);
ok(hidden===expectedGated);
dom.window.close();
}

if(process.argv.length===2){
  check("chronology","tool",41,23,17,"alarm_transitions/chronology");
  console.log("Chronological audit checked 41 proposals for blind rendering and forward access.");
}else if(process.argv.length===3&&process.argv[2]==="--union"){
  check("union","tool",292,93,196,"phase2/union_tool");
  check("union","text",251,85,163,"phase2/union_text");
  console.log("Integrated audit checked 543 follow-ups across two local packets. No answers entered.");
}else if(process.argv.length===3&&process.argv[2]==="--independent"){
  check("independent","tool",413,100,307,"independent_tool");
  console.log("Independent packet passed all 413 navigation checks with no responses.");
}else{
  if(process.argv.length!==3||process.argv[2]!=="--complete")throw new Error("Use without arguments, --union, --complete or --independent");
  check("complete","tool",315,97,215,"phase2/complete_tool");
  console.log("Complete instrument checked for inert rendering and chronological access.");
}
