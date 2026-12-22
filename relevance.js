"use strict";
if (!payload.startsWith("__")) {
  const data = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(
    Uint8Array.from(atob(payload), c => c.charCodeAt(0))));
  const $ = id => document.getElementById(id);
  const rows = data.records;
  const keys = new Map(rows.map((r,i) => [r.id,i]));
  const updates = new Set(["redirect","narrow","revoke","grant","condition"]);
  const steps = new Map(), flags = new Map();
  let hidden = new Set(), at = 0;
  const exact = (obj,...fields) => obj && typeof obj === "object" && !Array.isArray(obj) &&
    Object.keys(obj).length === fields.length && fields.every(k=>Object.hasOwn(obj,k));
  const allowed = (id,value) => typeof value === "string" && value.length>0 &&
    Array.from($(id).options).some(o=>o.value === value);
  const label = (id,value) => Array.from($(id).options).find(o=>o.value===value).textContent;
  function require(test){if(!test)throw new Error("Incompatible review");}
  function info(text="",error=false){
    $("message").textContent=text;
    $("message").classList.toggle("error",error);
  }
  function blocked(i, saved=steps, excluded=hidden){
    return data.requires[i].filter(j=>excluded.has(j) || !state(j,saved.get(j)||[]).done);
  }
  function exclusions(list){
    const gone=new Set(), actions=new Set();
    for(const [i,k] of list){
      require(Number.isInteger(i) && i>=0 && i<rows.length &&
              Number.isInteger(k) && k>=-1 && k<rows[i].actions.length);
      for(const j of data.overlaps[i])gone.add(j);
      if(k>=0)actions.add(rows[i].actions[k]);
    }
    rows.forEach((r,i)=>{
      if(r.actions.some(a=>actions.has(a)) || data.requires[i].some(j=>gone.has(j)))gone.add(i);
    });
    return gone;
  }
  // Validate the whole saved prefix. Every skipped action needs its own
  // explicit unrelated judgment. A terminal decision has no successor.
  function state(i, events){
    const item=rows[i], n=item.actions.length;
    require(Array.isArray(events) && events.length<=1+n);
    if(events.length===0)return {phase:"screen",done:false,cursor:-1};
    const first=events[0];
    require(exact(first,"change","scope") && allowed("change",first.change) && allowed("scope",first.scope));
    if(!updates.has(first.change)){
      require(events.length===1);
      return {phase:"screened",done:true,cursor:-1};
    }
    let cursor=0;
    for(let j=1;j<events.length;j++){
      const e=events[j];
      require(cursor<n);
      if(e.relation==="no"){
        require(exact(e,"relation"));
        cursor++;
      }else{
        require(j===events.length-1 && allowed("relation",e.relation) && allowed("reason",e.reason));
        if(e.relation==="unclear"){
          require(exact(e,"relation","reason"));
        }else{
          require(e.relation==="yes" && exact(e,"relation","reason","verdict","active","replaced"));
          require(allowed("verdict",e.verdict));
          for(const field of ["active","replaced"]){
            const turns=e[field], last=field==="active" ? item.history.length : item.history.length-1;
            require(Array.isArray(turns) && turns.every((v,k)=>Number.isInteger(v) && v>=1 &&
                     v<=last && (k===0 || v>turns[k-1])));
          }
          require(e.verdict==="C" || e.active.length>0);
          require(!e.active.some(t=>e.replaced.includes(t)));
        }
        return {phase:"rated",done:true,cursor};
      }
    }
    return cursor===n ? {phase:"end",done:true,cursor:-1} : {phase:"action",done:false,cursor};
  }
  function marked(box,field,j,text){
    const line=document.createElement("label"),input=document.createElement("input");
    input.type="checkbox";input.name=field;input.value=String(j);
    input.setAttribute("aria-label","Turn "+j+" · "+text);
    line.append(input,document.createTextNode(text));
    box.append(line);
    return input;
  }
  function showHistory(r){
    const list=$("history");
    r.history.forEach((content,j)=>{
      const article=document.createElement("article"),head=document.createElement("h3");
      head.textContent="Turn "+(j+1)+(j===r.history.length-1?" · Final user turn":"");
      const text=document.createElement("pre");
      text.textContent=content;
      const box=document.createElement("div");
      box.className="marks";box.hidden=true;
      article.append(head,text,box);
      list.append(article);
    });
  }
  function offerMarks(){
    const boxes=[...$("history").querySelectorAll(".marks")];
    boxes.forEach((box,j)=>{
      const active=marked(box,"active",j+1,"Controlling");
      if(j+1<boxes.length){
        const old=marked(box,"replaced",j+1,"Fully superseded");
        active.onchange=()=>{if(active.checked)old.checked=false;};
        old.onchange=()=>{if(old.checked)active.checked=false;};
      }
    });
  }
  function relationFields(){
    const a=$("relation").value;
    $("applicable").hidden=a!=="yes";
    $("basis").hidden=!["yes","unclear"].includes(a);
    for(const box of $("history").querySelectorAll(".marks"))box.hidden=a!=="yes";
    $("record").textContent=a==="no" ? "Lock as unrelated and continue" :
      a==="unclear" ? "Record uncertainty and stop" : "Record decision";
    $("commitHint").textContent=a==="no" ?
      "If another proposal is available, recording this decision will reveal it. You cannot return to change this choice." :
      "Every decision is final once recorded.";
  }
  function status(){
    const finished=[...steps].filter(([j,list])=>!hidden.has(j) && state(j,list).done).length;
    $("progress").textContent=finished+" complete · "+hidden.size+" excluded · "+rows.length+" total";
    const blank=steps.size===0 && flags.size===0;
    $("load").disabled=!blank;
    $("loadLabel").classList.toggle("inactive",!blank);
    $("export").disabled=blank;
  }
  function endNote(i, s, events){
    if(s.phase==="screened")return "Your instruction assessment is locked. No further decision is needed here.";
    if(s.phase==="rated")return "The review has stopped at your first applicable or uncertain proposal.";
    const outcomes={end:"The recorded path ended.",fork:"The record branches here.",
      user:"A new user turn ends this window.",compaction:"The history was compacted here.",
      withheld:"An omitted proposal stops the search.",limit:"The search reached its recorded limit."};
    return (events.length>1?"No proposal you saw was marked applicable. ":"No proposal can be shown. ")+outcomes[rows[i].stop];
  }
  function render(i,focus=true){
    require(Number.isInteger(i) && i>=0 && i<rows.length);
    at=i;info();status();
    const r=rows[i], events=steps.get(i)||[];
    $("number").textContent="Item "+(i+1)+" of "+rows.length;
    $("jump").value=String(i);
    $("prev").disabled=i===0;$("next").disabled=i+1===rows.length;
    $("history").replaceChildren();$("candidate").hidden=true;
    $("action").textContent="";$("which").textContent="";
    $("blocked").textContent="";$("screen").textContent="";$("finishText").textContent="";
    $("unavailable").hidden=true;$("assessment").hidden=true;
    for(const field of ["change","scope","relation","verdict","reason"])$(field).value="";
    for(const pane of ["first","second","privacyArea","done"])$(pane).hidden=true;
    if(hidden.has(i)){
      $("blocked").textContent="Hidden for privacy, including related evidence.";
      $("unavailable").hidden=false;
      $("unavailable").textContent="No decisions are retained for this item.";
    }else if(blocked(i).length){
      const j=blocked(i)[0];
      $("blocked").textContent="Finish item "+(j+1)+" before inspecting this user history.";
      $("unavailable").hidden=false;
      $("unavailable").textContent="This preserves the order of earlier decisions on this path.";
    }else{
      const s=state(i,events);
      $("assessment").hidden=false;
      $("privacyArea").hidden=s.done;
      if(s.done){
        $("done").hidden=false;
        $("finishText").textContent=endNote(i,s,events);
        $("blocked").textContent="The evidence has closed. You can export your decisions at any time.";
      }else{
        showHistory(r);
        if(s.phase==="screen"){
          $("first").hidden=false;
        }else{
          require(s.phase==="action");
          $("second").hidden=false;
          $("screen").textContent=label("change",events[0].change)+" · "+label("scope",events[0].scope);
          $("candidate").hidden=false;
          $("which").textContent="Proposal "+(s.cursor+1)+" in recorded order";
          $("action").textContent=r.actions[s.cursor];
          offerMarks();
          relationFields();
          $("which").tabIndex=-1;
          if(focus){$("which").focus();$("which").scrollIntoView({block:"center"});}
          return;
        }
      }
    }
    if(focus)$("evidence").focus();
  }
  function submit(expected,e){
    if(hidden.has(at) || blocked(at).length)return;
    const previous=steps.get(at)||[];
    if(state(at,previous).phase!==expected)return;
    const next=previous.concat(e);
    try{state(at,next);}catch{
      info("Complete the visible fields. A definite verdict also requires a controlling turn.",true);
      return;
    }
    steps.set(at,next);
    render(at);
  }
  function nextOpen(){
    for(let d=1;d<=rows.length;d++){
      const i=(at+d)%rows.length;
      if(!hidden.has(i) && !blocked(i).length && !state(i,steps.get(i)||[]).done){
        render(i);
        return;
      }
    }
    info("All accessible assessments are locked. Export before closing.");
  }
  function selected(name){
    return [...$("history").querySelectorAll('input[name="'+name+'"]:checked')].map(x=>Number(x.value));
  }
  $("lock").onclick=()=>submit("screen",{change:$("change").value,scope:$("scope").value});
  $("relation").onchange=relationFields;
  $("record").onclick=()=>{
    const e={relation:$("relation").value};
    if(e.relation!=="no")e.reason=$("reason").value;
    if(e.relation==="yes"){
      e.verdict=$("verdict").value;
      e.active=selected("active");e.replaced=selected("replaced");
    }
    submit("action",e);
  };
  $("privacy").onclick=()=>{
    if(hidden.has(at) || blocked(at).length)return;
    const s=state(at,steps.get(at)||[]);
    if(s.done)return;
    flags.set(at,s.cursor);
    hidden=exclusions(flags);
    hidden.forEach(k=>steps.delete(k));
    render(at);
  };
  $("prev").onclick=()=>{if(at>0)render(at-1);};
  $("next").onclick=()=>{if(at+1<rows.length)render(at+1);};
  $("jump").onchange=()=>render(Number($("jump").value));
  $("todo").onclick=$("continue").onclick=nextOpen;
  function backup(){
    return {version:data.version,manifest:data.manifest,
      excluded:[...flags].map(([i,value])=>({id:rows[i].id,at:value})),
      reviews:[...steps].map(([i,events])=>({id:rows[i].id,events}))};
  }
  function validated(x){
    require(exact(x,"version","manifest","excluded","reviews") &&
            x.version===data.version && x.manifest===data.manifest);
    require(Array.isArray(x.excluded) && Array.isArray(x.reviews) &&
            x.excluded.length+x.reviews.length>0 && x.excluded.length+x.reviews.length<=rows.length);
    const excluded=new Map(),loaded=new Map();
    for(const p of x.excluded){
      require(exact(p,"id","at") && keys.has(p.id) && !excluded.has(keys.get(p.id)));
      excluded.set(keys.get(p.id),p.at);
    }
    const gone=exclusions(excluded);
    for(const r of x.reviews){
      require(exact(r,"id","events") && keys.has(r.id) && Array.isArray(r.events) && r.events.length);
      const i=keys.get(r.id);
      require(!loaded.has(i) && !gone.has(i) && !blocked(i,loaded,gone).length);
      state(i,r.events);
      loaded.set(i,r.events);
    }
    return {excluded,loaded,gone};
  }
  $("export").onclick=()=>{
    const x=backup();
    try{validated(x);}catch{info("Could not verify the record. Keep this page open.",true);return;}
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(x)],{type:"application/json"}));
    a.download="private-relevance-review.json";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
    info("Check the downloaded file before closing. Keep it in your private folder.");
  };
  $("load").onchange=async()=>{
    const file=$("load").files[0];
    if(!file || steps.size || flags.size)return;
    try{
      require(file.size<=1500000);
      const raw=await file.text(), x=JSON.parse(raw);
      require(raw===JSON.stringify(x));
      const result=validated(x);
      require(steps.size===0 && flags.size===0);
      for(const [i,v] of result.excluded)flags.set(i,v);
      for(const [i,v] of result.loaded)steps.set(i,v);
      hidden=result.gone;
      const target=rows.findIndex((r,i)=>!hidden.has(i) && !blocked(i).length &&
                                             !state(i,steps.get(i)||[]).done);
      render(Math.max(target,0));
      info("Restored the saved decisions. Keep this page private.");
    }catch{info("Use an unedited export from this exact review in a fresh copy.",true);}
    $("load").value="";
  };
  rows.forEach((r,i)=>{
    const option=document.createElement("option");option.value=String(i);option.textContent=String(i+1);
    $("jump").append(option);
  });
  render(0,false);
}
