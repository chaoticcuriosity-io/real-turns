// Local structural checks only. No change, relation, exclusion or score is entered.
"use strict";
const fs=require("node:fs"), {JSDOM,VirtualConsole}=require("jsdom");
const read=s=>fs.readFileSync(s,"utf8").replace(/^\uFEFF/,"").replace(/\r\n/g,"\n");
function ok(x){if(!x)throw new Error("Sequence review check failed");}
function check(){
  const source=read("private/relevance_tool.html");
  const template=read("relevance.html"),logic=read("relevance.js");
  const payload=source.match(/const payload="([a-zA-Z0-9+\/=]+)";/)[1];
  const packet=JSON.parse(Buffer.from(payload,"base64").toString("utf8"));
  const index=JSON.parse(read("private/relevance_tool.json"));
  ok(index.manifest===packet.manifest&&packet.version==="74-first-relevant-v1");
  ok(packet.records.length===413&&index.keys.length===413);
  ok(template.replace("__PRIVATE_PAYLOAD__",payload).replace("__LOCAL_REVIEW__",logic)===source);
  ok(!/innerhtml|outerhtml|fetch\(|sendbeacon|localstorage|sessionstorage|document\.write|eval\(|https?:|xmlhttprequest/i.test(template+logic));
  ok(logic.includes('$("action").textContent=r.actions[s.cursor]'));
  const dom=new JSDOM(source,{runScripts:"outside-only",virtualConsole:new VirtualConsole()});
  const w=dom.window, d=w.document, $=id=>d.getElementById(id);
  w.TextDecoder=TextDecoder;
  w.Element.prototype.scrollIntoView=()=>{};
  w.eval(d.querySelector("script").textContent);
  let gated=0, proposals=0, any=0, requirements=0;
  ok($("jump").options.length===413);
  for(let i=0;i<413;i++){
    const v=packet.records[i], h=index.records[v.id];
    ok(Object.keys(v).sort().join(",")==="actions,history,id,stop");
    ok(index.keys[i]===v.id&&v.stop===h.stop&&v.history.length===h.history.length);
    ok(h.actions.length===v.actions.length&&h.strict<=v.actions.length);
    ok(v.actions.length<=8&&v.actions.length===new Set(v.actions).size);
    ok(packet.requires[i].every(j=>j<i&&packet.overlaps[i].includes(j)));
    ok(packet.overlaps[i].includes(i)&&packet.overlaps[i].every(j=>packet.overlaps[j].includes(i)));
    proposals+=v.actions.length;any+=Number(v.actions.length>0);requirements+=packet.requires[i].length;
    const unavailable=packet.requires[i].length>0;
    if(i<100)ok(!unavailable);
    gated+=Number(unavailable);
    $("jump").value=String(i);$("jump").dispatchEvent(new w.Event("change"));
    ok($("assessment").hidden===unavailable&&$("first").hidden===unavailable);
    if(unavailable)ok(!$("history").textContent);
    else{
      const visible=[...d.querySelectorAll("article pre")];
      ok(visible.length===v.history.length);
      ok(visible.every((p,j)=>p.textContent===v.history[j]&&!p.children.length));
      // An incomplete screen must not unlock anything.
      $("lock").click();
      ok(!$("first").hidden&&$("message").classList.contains("error"));
    }
    ok(!$("action").textContent&&!$("which").textContent&&$("candidate").hidden&&$("second").hidden);
    ok(!$("change").value&&!$("scope").value&&!$("relation").value);
    ok($("export").disabled&&!$("load").disabled);
    ok(!d.querySelector("a,img,iframe,object,form,link,article input"));
  }
  ok(gated===307&&requirements===1245&&any===164&&proposals===678);
  $("todo").click();
  ok(!$("assessment").hidden&&$("candidate").hidden&&$("export").disabled);
  dom.window.close();
}
try{check();console.log("Verified 413 unassessed items, 307 gated and 678 hidden proposals.");}
catch(e){console.error("Stopped while testing the private sequence instrument.");process.exitCode=1;}
