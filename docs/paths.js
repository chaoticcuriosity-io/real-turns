"use strict";
(() => {
  const get = id => document.getElementById(id);
  const set = (id, text) => { get(id).textContent = String(text); };
  const percent = x => (x*100).toFixed(1)+"%";
  const {projects, targets, earlier} = window.pathCounts;
  const combined = Object.values(projects);
  const sum = fn => combined.reduce((a, v) => a+fn(v), 0);
  if (targets.targets !== sum(p=>p.cohort.shown) || targets.n !== targets.targets+targets.additional ||
      earlier.n !== sum(p=>p.nominees) || earlier.n !== earlier.matched || earlier.earlier_additional !== 2 ||
      Object.values(projects).some(p=>p.cohort.shown+p.cohort.absent+p.cohort.censored!==p.cohort.n))
    throw new Error("Incompatible public counts");
  for(const kind of ["shown","absent","censored"]) set(kind, sum(p=>p.cohort[kind]));
  set("updates",sum(p=>p.updates));
  set("nominated",earlier.n);
  set("unresolved",earlier.n);

  function reading(id,x,n) {
    const el=get(id);
    el.classList.toggle("hidden",x==null);
    if(x==null){el.textContent="Withheld";return;}
    const suffix=document.createElement("small");
    suffix.textContent=" / "+n;
    el.replaceChildren(String(x),suffix);
  }
  function section(count,text,variable) {
    const field=document.createElement("div"), value=document.createElement("b"), brief=document.createElement("span");
    if(variable)field.className="variable";
    field.setAttribute("role","listitem");
    value.textContent=count;
    brief.textContent=text;
    field.append(value,brief);
    get("composition").append(field);
  }
  function draw(){
    const project=get("project").value, frame=get("frame").value;
    const p=projects[project], cell=p[frame], n=cell.windows, q=cell.keep;
    const exact=q.mode==="exact", full=frame==="all", first=full?p.latest:null;
    const pairedName=(project==="excel"?"Pi for Excel":"Pi Mono")+" · "+(full?"Whole window":"Before bundles");
    set("study",pairedName);
    set("kind",exact?"Exact range":"Outer limits");
    get("chart").classList.toggle("outward",!exact);
    set("lowlabel",exact?"Every request":"Lower limit");
    set("highlabel",exact?"At least one request":"Upper limit");
    reading("low",q.lower,n);
    reading("high",q.upper,n);
    reading("first",first,n);
    get("point").hidden=get("dot").hidden=first==null;
    get("point").style.left=first==null?"":(100*first/n)+"%";
    get("range").style.left=(100*q.lower/n)+"%";
    get("range").style.width=(100*(q.upper-q.lower)/n)+"%";
    set("band",exact?"Possible share over the recorded queries":"Protected limits on the possible share");
    get("split").hidden=!exact;
    get("composition").replaceChildren();
    set("variation","");
    if(exact){
      set("conclusion","The first request gives a majority. Later requests can take it below half.");
      set("reason","The latest message appears under every query in "+q.lower+" windows and at least once in "+q.upper+". The difference is "+q.variable+" windows in which the choice matters.");
      section(q.lower,"Retained every time",false);
      section(first-q.lower,"Kept first, lost on a later request",true);
      section(q.upper-first,"Missed first, found on a later request",true);
      section(n-q.upper,"Never retained",false);
      set("variation",q.variable+" of "+n+" windows vary ("+percent(q.fraction)+"). Equal weight per linked group gives "+percent(q.equal_groups)+". The conditional 95% interval for the window fraction is "+percent(q.low95)+" to "+percent(q.high95)+" from 5,000 draws of whole linked groups. We count variation in retrieval without assuming the user changed an instruction.");
    }else if(q.lower*2>n){
      set("conclusion","Even the lower limit exceeds half the windows.");
      set("reason","Every allowed choice keeps the newest message in a majority, given one visible request per window. The exact range and number that vary are withheld.");
    }else{
      set("conclusion","The published limits leave the majority question open.");
      set("reason","The protected range crosses half. The true range could be narrower. Its endpoints and the first-request count for this subset are withheld.");
    }
    const z=cell.disagreement;
    const span=(a,b)=>a+" to "+b+" of "+n;
    set("alarm-first",full?span(p.alarms.changes_low,p.alarms.changes_high):"Withheld on this subset");
    set("alarm-limits",span(z.lower,z.upper));
    set("alarm-note",pairedName+". "+
        (z.lower?"Even the protected lower limit implies disagreement in at least "+z.lower+
          " windows under every allowed selection.":"These limits alone establish no strictly positive lower bound.")+
        " The gap between the limits cannot tell us how many windows depend on the proposal.");
    set("windows",n); set("multiple",cell.multiple); set("actions",cell.opportunities); set("groups",cell.groups);
    set("frameNote","¹ Distinct within each window across "+cell.sessions+" sessions. "+
        (full?"Use one eligible request per window, including requests in the same assistant message.":"Stop before the first assistant message that contains several requests. The smaller set overlaps the whole-window analysis.")+
        " Relevance is unknown.");
    get("pin").setAttribute("href","#"+project+"-"+frame);
    get("panel").hidden=false;
  }
  function open(){
    const match=/^#(excel|mono)-(all|before_bundle)$/.exec(location.hash);
    if(match){
      get("project").value=match[1];
      get("frame").value=match[2];
    }
    draw();
  }
  for(const id of ["project","frame"])get(id).addEventListener("change",()=>{
    draw();
    const fragment=get("pin").getAttribute("href");
    try{history.replaceState(null,"",fragment);}catch{location.hash=fragment;}
  });
  window.addEventListener("hashchange",open);
  open();
})();
