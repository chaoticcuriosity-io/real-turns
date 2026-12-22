// Only verified aggregate counts. No individual proposal or inferred label.
(() => {
  "use strict";
  const el = id => document.getElementById(id);
  const put = (id,v) => { el(id).textContent=String(v); };
  const {sets,panels} = window.reviewBounds;
  const model={q1:"Qwen 1.5B",phi:"Phi Mini",q7:"Qwen 7B",m7:"Mistral 7B"};
  const project={mono:"Pi Mono",excel:"Pi for Excel"};
  const question={
    fixed:"A proposal matters if it falls on just one of the two lists built from mean scores for at least one reader.",
    averaged:"A proposal matters if its number of appearances changes when the evidence changes for at least one reader.",
    transfer:"To find qualifying conflicts that both lists missed in this sample, every paired proposal can matter."
  };
  const choices=Array.from(document.querySelectorAll("button[data-target]"));
  const cells=Array.from({length:sets.transfer.n},()=>document.createElement("span"));
  el("points").replaceChildren(...cells);
  for(const panel of panels){
    const [f,m]=panel.code.split("-");
    el("panel").add(new Option(project[f]+" · "+model[m],panel.code));
  }
  const signed=v=>(v>0?"+":v<0?"−":"")+Math.abs(v).toFixed(3);
  const text=label=>document.createTextNode(label);
  function emphasize(id,a,b,c){
    const value=document.createElement("strong");
    value.textContent=b;
    el(id).replaceChildren(text(a),value,text(c));
  }
  function show(which,code,save=false){
    const active=Object.hasOwn(sets,which)?which:"fixed";
    const r=sets[active];
    for(const btn of choices)btn.setAttribute("aria-pressed",String(btn.dataset.target===active));
    put("needed",r.n);
    put("question",question[active]);
    put("sel",r.n+" relevant");
    put("rest",(cells.length-r.n)+" outside");
    cells.forEach((node,j)=>node.classList.toggle("on",j<r.n));
    put("asked",r.n);
    put("earlier",r.extra);
    put("closed",r.closure);
    emphasize("deps","Of these "+r.n+" targets, ",r.gated+" depend on earlier judgments",
      ". Including every prerequisite gives "+r.shown+" shown actions, "+r.censored+
      " withheld actions and "+r.absent+" follow-ups with no recorded action. These sets overlap across questions.");
    const p=panels.find(x=>x.code===code)||panels.find(x=>x.code==="excel-q1");
    el("panel").value=p.code;
    const hash="#"+active+"-"+p.code;
    el("permalink").setAttribute("href",hash);
    if(save&&location.hash!==hash)history.replaceState(null,"",hash);
    put("minb",signed(p.lower/p.displays));
    put("meaning",p.lower<0?"The average across displays can still favor full history.":
        p.lower===0?"A tie is still compatible with the largest fixed-list advantage.":
        "At this margin the average across displays must also favor retrieval.");
    put("margin",p.slots+" slots in each list. Up to "+p.m+" more conflicts on the fixed retrieval list. "+
        (p.threshold===null?"No margin on A forces B above zero.":
        "A lead of at least "+p.threshold+" on A forces B above zero."));
    put("tie",p.full_tie||p.bm1_tie?"A fixed list has a cutoff tie. This result uses the original tie break.":
        p.allowance?"No fixed list has a cutoff tie. Ties on individual displays can move the bound by at most "+
        p.allowance+"/"+p.displays+" per list.":"There are no cutoff ties in either policy.");
    // The axis is symmetric. The caps are a worst-case tie allowance,
    // clipped at the plot limits. No simulated observations enter the figure.
    const scale=484/Math.max(p.max_b,1);
    const tip=500+p.lower*scale;
    const lo=Math.max(16,tip-p.allowance*scale),hi=Math.min(984,tip+p.allowance*scale);
    const set=(name,s)=>el(name).setAttribute("d",s);
    set("stem","M500 44 H"+tip);
    set("range",p.allowance?"M"+lo+" 17 V30 M"+hi+" 17 V30 M"+lo+" 23.5 H"+hi:"");
    set("tip","M"+tip+" 30 l12 14 -12 14 -12 -14 Z");
    for(const k of ["minb","stem","tip"])el(k).classList.toggle("negative",p.lower<0);
    put("low",signed(-p.max_b/p.displays));
    put("high",signed(p.max_b/p.displays));
    emphasize("reverse","In the other direction, B must be strictly above ",
      p.reverse_limit+"/"+p.displays+" per list"," before it alone implies that A favors retrieval.");
    if(p.width_b!==null&&p.total_b>0){
      emphasize("remaining","Even if all 51 original positions were resolved, ",
        (100*p.width_b/p.total_b).toFixed(1)+"% of the original range for B",
        " would remain. There are "+p.left_b+" additional proposals with a nonzero weight here.");
    }else put("remaining","The remaining width is withheld or has no positive denominator.");
  }
  function restore(){
    const [a,...parts]=location.hash.slice(1).split("-");
    show(a,parts.join("-"));
  }
  for(const choice of choices)choice.addEventListener("click",()=>show(choice.dataset.target,el("panel").value,true));
  el("panel").addEventListener("change",()=>show(choices.find(b=>b.getAttribute("aria-pressed")==="true").dataset.target,el("panel").value,true));
  window.addEventListener("hashchange",restore);
  restore();
  el("targets").hidden=false;
  el("bound").hidden=false;
})();
