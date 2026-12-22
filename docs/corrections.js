(() => {
  "use strict";
  const $ = id=>document.getElementById(id);
  const controls = ["frame","reader","mode"].map($);
  const source = window.corrections;
  const fallback = "direction-q32-enum";
  const rows = [
    ["strict","Strict success","Correct with the request and recognizes its absence"],
    ["generous","Relaxed success","Uncertainty also accepted for absence"],
    ["unsupported","Definite without the request","Answer of yes or no in the earlier view"]
  ];
  const node = (type,text="",cls="")=>{
    const n=document.createElement(type);
    if(cls) n.className=cls;
    n.textContent=text;
    return n;
  };
  const signed = (n,d=0)=> (n>0?"+":n<0?"−":"")+Math.abs(n).toFixed(d);
  const shift = (n)=>n>0?"rose by "+n:n<0?"fell by "+(-n):"did not change";
  function row(r,meta) {
    const [metric,title,definition]=meta, a=r.original[metric], b=r.explicit[metric];
    const section=node("section","","calc"), text=node("div"), pair=node("div","","pair");
    section.id=metric;
    text.append(node("h3",title),node("p",definition));
    if(a===null||b===null) {
      section.classList.add("missing");
      pair.textContent="Withheld for privacy";
      section.append(text,pair);
      return section;
    }
    const net=node("div",signed(b-a),"difference");
    net.append(node("small","net change"));
    for(const [value,wording] of [[a,"One word"],[b,"One word as JSON"]]) {
      const el=node("div","","scale"), bar=node("meter");
      bar.min=0; bar.max=r.n; bar.value=value;
      bar.setAttribute("aria-label",title+", "+wording);
      bar.setAttribute("aria-valuetext",value+" out of "+r.n);
      const label=node("b",String(value)); label.setAttribute("aria-hidden","true");
      const cue=node("span",wording==="One word"?"Word":"JSON","cue");
      cue.setAttribute("aria-hidden","true");
      el.append(cue,bar,label); pair.append(el);
    }
    section.append(text,pair,net);
    return section;
  }
  function display(key) {
    const id=Object.hasOwn(source,key)?key:fallback;
    const r=source[id], a=r.original,b=r.explicit;
    id.split("-").forEach((x,i)=>{controls[i].value=x;});
    $("base").textContent="Counts out of "+r.n+" replies · "+r.groups+" storage groups";
    $("chart").replaceChildren(...rows.map(meta=>row(r,meta)));
    $("pin").href="#"+id;
    const primary=id.startsWith("direction-")&&id.endsWith("-enum");
    const more=b.strict-a.strict, hidden=a.generous===null||a.unsupported===null;
    const s=["With the JSON instruction, strict successes "+shift(more)+"."];
    if(!hidden) {
      const fewer=b.generous-a.generous;
      s.push("Relaxed successes "+shift(fewer)+".");
      s.push("Definite answers without the correction "+shift(b.unsupported-a.unsupported)+".");
    }
    if(r.gains!==null && r.losses!==null) {
      s.push("The strict comparison had "+r.gains+" "+(r.gains===1?"gain":"gains")+" and "+r.losses+" "+(r.losses===1?"loss.":"losses."));
    }
    $("summary").textContent=s.join(" ");
    $("suppression").hidden=!(hidden||r.gains===null);
    const interval=[];
    if(primary){
      interval.push("Strict difference "+signed(100*more/r.n,2)+" percentage points. The 97.5% group interval runs from "+signed(100*r.lower,2)+" to "+signed(100*r.upper,2)+" points."+(r.lower<=0&&r.upper>=0?" It includes zero.":""));
    } else {
      interval.push("Secondary comparison. The primary test uses the first sample of shorter or longer requests with four quoted values.");
    }
    interval.push(r.low_net===r.high_net?"Allowing for invalid answers leaves the same strict difference.":"Allowing either outcome for invalid answers gives a strict difference of "+signed(r.low_net)+" to "+signed(r.high_net)+" replies.");
    $("uncertainty").textContent=interval.join(" ");
    $("panel").hidden=false;
  }
  function route(){display(location.hash.slice(1));}
  for(const e of controls) e.addEventListener("change",()=>{
    const key=controls.map(n=>n.value).join("-");
    display(key);
    try{history.replaceState(null,"","#"+key);}catch{location.hash=key;}
  });
  window.addEventListener("hashchange",()=>{if(location.hash!=="#method" && location.hash!=="#main") route();});
  route();
})();
