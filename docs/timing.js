"use strict";
(() => {
  const get = id=>document.getElementById(id);
  const controls = document.querySelectorAll("[data-cap]");
  const counts = window.timingRows;
  const fmt = value=>value.toLocaleString("en-US");
  const names = [
    ["By the marker","Any alarm up to and including it"],
    ["On the proposal","Even with an earlier alarm"],
    ["First alarm there","No earlier alarm in the session"]
  ];
  let cap="5";
  function node(name,txt,cls) {
    const element=document.createElement(name);
    if(txt!==null)element.textContent=txt;
    if(cls)element.className=cls;
    return element;
  }
  function svg(name,atts){
    const el=document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [field,value] of Object.entries(atts))el.setAttribute(field,value);
    return el;
  }
  function series(i,n,x) {
    const el=node("div",null,"series");
    const title=node("div",null,"when");
    title.append(node("strong",names[i][0]),node("span",names[i][1]));
    const frame=svg("svg",{viewBox:"0 0 400 32",preserveAspectRatio:"none","aria-hidden":"true"});
    frame.append(svg("rect",{x:0,width:400,y:6,height:20,fill:"#e3ece8"}));
    if(n!==null)frame.append(svg("rect",{x:0,width:n*10,y:6,height:20,fill:"#01675d","class":"actual"}));
    for(const p of [100,200,300]){
      frame.append(svg("line",{x1:p,x2:p,y1:6,y2:26,stroke:"white","stroke-width":1}));
    }
    frame.append(svg("line",{x1:x*10,x2:x*10,y1:1,y2:31,stroke:"white","stroke-width":6}));
    frame.append(svg("line",{x1:x*10,x2:x*10,y1:1,y2:31,stroke:"#ac4322","stroke-width":3,"class":"benchmark"}));
    const label=node("div",null,"values");
    const one=node("span",n===null?"Withheld":n+" / 40","observed");
    if(n===null)el.classList.add("withheld");
    one.prepend(node("span","Observed ","hide"));
    const two=node("span",x.toFixed(2),"reference");
    two.prepend(node("span","Equal placement ","hide"));
    label.append(one,two);
    el.append(title,frame,label);
    return el;
  }

  function render(){
    const id=get("policy").value+"-"+cap;
    const d=counts[id],o=d.observed,r=d.reference;
    controls.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.cap===cap)));
    get("plot").replaceChildren(...names.map((_,i)=>series(i,o[i],r[i])));
    const gap=o[0]-o[1];
    get("difference").replaceChildren(node("strong",gap+" of 40 sessions "),"had earlier alarms only. Equal placement gives "+(r[0]-r[1]).toFixed(2)+" on average.");
    get("proposals").textContent=fmt(d.flagged)+" / 15,682";
    get("volume").textContent=(100*d.flagged/15682).toFixed(2)+"% in the test. The cutoff used "+fmt(d.used)+" of "+fmt(d.limit)+" slots in calibration.";
    get("unmarked").textContent=fmt(o[3])+" / 529";
    get("control").textContent=(100*o[3]/529).toFixed(2)+"% had at least one alarm. Equal placement gives "+r[3].toFixed(2)+" sessions.";
    get("current").setAttribute("href","#"+id);
    get("display").hidden=false;
  }
  function restore(){
    let key=location.hash.slice(1);
    if(!Object.hasOwn(counts,key))key="full-full-5";
    cap=key.split("-")[2];
    get("policy").value=key.slice(0,key.lastIndexOf("-"));
    render();
  }
  function update(){
    render();
    const url=get("current").getAttribute("href");
    try{history.replaceState(null,"",url);}catch{location.hash=url;}
  }
  get("policy").addEventListener("change",update);
  for(const button of controls)button.addEventListener("click",()=>{cap=button.dataset.cap;update();});
  window.addEventListener("hashchange",restore);
  restore();
})();
