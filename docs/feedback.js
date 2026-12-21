"use strict";
(()=>{
  const $=id=>document.getElementById(id);
  const all=window.feedbackCounts;
  const buttons=[...document.querySelectorAll("[data-age]")];
  const keys=buttons.map(b=>b.dataset.age);
  const fmt=n=>n.toLocaleString("en-US");
  const fraction=(v,n)=>fmt(v)+" / "+fmt(n);
  const label=h=>h==="boundary"?"Boundary":h==="all"?"Indefinite":h;
  const name=h=>Number.isFinite(+h)?h+" proposal"+(h==="1"?"":"s"):label(h);
  const role=$("frame"), fallback=$("fallback");
  let active="boundary";
  function set(id,value){$(id).textContent=value;}
  function draw(data){
    const target=$("geometry");
    target.replaceChildren();
    const pts=data.points;
    const long=role.value==="alternating";
    const xCap=long?22000:10000,yCap=long?160:64;
    const X=n=>55+510*n/xCap,Y=n=>250-216*n/yCap;
    const x=k=>X(pts[k].outside),y=k=>Y(pts[k].later);
    function mark(type,attrs,text,container=target){
      const g=document.createElementNS("http://www.w3.org/2000/svg",type);
      for(const [k,v] of Object.entries(attrs)) g.setAttribute(k,v);
      if(text!==undefined)g.textContent=text;
      container.appendChild(g);
      return g;
    }
    for(let i=0;i<=4;i++){
      const q=yCap*i/4;
      mark("line",{x1:X(0),y1:Y(q),x2:X(xCap),y2:Y(q),class:"guide"});
      mark("text",{x:X(0)-10,y:Y(q)+5,"text-anchor":"end"},q);
    }
    for(let n=0;n<=xCap;n+=long?5000:2500) {
      mark("text",{x:X(n),y:Y(0)+28,"text-anchor":"middle"},fmt(n));
    }
    mark("path",{d:"M"+X(0)+" "+y(active)+"H"+x(active)+"V"+Y(0),class:"pin"});
    mark("polyline",{points:keys.slice(0,-1).map(k=>x(k)+","+y(k)).join(" "),class:"path"});
    for(const k of keys){
      const c=x(k),d=y(k),isBoundary=k==="boundary";
      const color=isBoundary?"#ad4320":"#00685c";
      const group=mark("g",{class:"spot"});
      mark("title",{},name(k)+" · "+fmt(pts[k].outside)+" other error displays, "+fmt(pts[k].later)+" later pairs",group);
      mark("circle",{cx:c,cy:d,r:16,fill:"transparent"},undefined,group);
      if(k===active)mark("circle",{cx:c,cy:d,r:13,fill:"white",stroke:color,"stroke-width":2.5},undefined,group);
      if(isBoundary)mark("path",{d:"M"+c+" "+(d-10)+"l10 10 -10 10 -10 -10Z",fill:color,stroke:"white"},undefined,group);
      else mark("circle",{cx:c,cy:d,r:7,fill:color,stroke:"white","stroke-width":1.5},undefined,group);
      const offsetX=isBoundary?0:k==="1"?-19:k==="16"?12:-13;
      const offsetY=k==="1"?-16:k==="16"?26:k==="all"?-24:isBoundary?-23:-18;
      mark("text",{x:c+offsetX,y:d+offsetY,"text-anchor":k==="all"||k==="2"||k==="4"?"end":k==="16"?"start":"middle",
        class:"labeltext"+(isBoundary?" marked":"")},label(k),group);
      group.addEventListener("click",()=>{active=k;render();});
    }
  }
  function render(){
    const key=role.value+"-"+fallback.value;
    const a=all[key],r=a.points[active];
    for(const b of buttons)b.setAttribute("aria-pressed",String(b.dataset.age===active));
    const url="#"+key+"-"+active;
    $("permalink").setAttribute("href",url);
    if(location.hash!==url)try{history.replaceState(null,"",url);}catch(e){ /* Direct file preview. */ }
    set("chosen",name(active)+" priority");
    set("pair",fraction(r.later,a.eligible));
    set("first",fraction(r.first,a.target));
    set("exposure",fraction(r.outside,a.away));
    set("texts",fraction(r.texts,a.prior));
    set("latest",fraction(r.results,a.n));
    set("ylabel","Later proposals keeping both messages · "+fmt(a.eligible)+" eligible");
    set("xlabel","Other proposals showing an error · "+fmt(a.away)+" eligible");
    const fewer=a.points.all.outside-r.outside;
    const lost=a.points.all.later-r.later;
    const baseline=active==="all";
    set("takeaway",baseline?
      "Prioritizing the last error indefinitely keeps "+fmt(r.later)+" later pairs. A newer error can still replace the marked one. The boundary rule keeps the same pairs with "+fmt(r.outside-a.points.boundary.outside)+" fewer other error displays.":
      "Compared with indefinite priority, this setting shows a flagged error at "+fmt(fewer)+" fewer other proposals. "+
      (lost?"It drops "+fmt(lost)+" later pairs that indefinite priority kept.":"It keeps the same later pairs. The boundary rule was designed to do this."));
    set("denom","First pairs require a marked result and a text-only turn. Later pairs cover subsequent proposals before a possible new instruction, from "+fmt(a.contributing)+" sessions. Other error displays exclude first proposals after any marked result, including mixed messages. Displays count selected messages. We did not measure review time.");
    set("limitation","After another possible instruction, we found "+fmt(a.challenge)+" later proposals where a marked message and a text-only turn were both available. Indefinite priority retained the pair at "+fmt(a.lost)+" of those points. The boundary rule retained none. A later message alone cannot tell us whether the older restriction still applied.");
    set("tabletitle","Counts across "+fmt(a.n)+" proposal messages in "+fmt(a.sessions)+" sessions. The selected setting is highlighted.");
    const body=$("data");
    body.replaceChildren();
    for(const k of keys){
      const v=a.points[k];
      const row=document.createElement("tr");
      if(k===active) row.className="active";
      const head=document.createElement("th");
      head.scope="row";head.textContent=name(k);row.appendChild(head);
      for(const field of ["first","later","outside","texts","results"]){
        const td=document.createElement("td");td.textContent=fmt(v[field]);row.appendChild(td);
      }
      body.appendChild(row);
    }
    draw(a);
  }
  function load(){
    const [p,q,h,...tail]=location.hash.slice(1).split("-");
    if(!tail.length&&Object.hasOwn(all,p+"-"+q)&&keys.includes(h)){
      role.value=p;fallback.value=q;active=h;
    }
    render();
  }
  for(const b of buttons) b.addEventListener("click",()=>{active=b.dataset.age;render();});
  for(const control of [role,fallback])control.addEventListener("change",render);
  window.addEventListener("hashchange",load);
  load();$("study").hidden=false;
})();
