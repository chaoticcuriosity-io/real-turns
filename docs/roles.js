"use strict";
(()=>{
  const $=id=>document.getElementById(id);
  const controls=[...document.querySelectorAll("[data-slot]")];
  const slots=controls.map(el=>el.dataset.slot);
  const pct=x=>x===0?"0%":x<.0001?"<0.01%":(100*x).toFixed(x<.01?2:1)+"%";
  const num=x=>x.toLocaleString("en-US");
  const weights=["rate","equal_session","equal_span"];
  let current="4";
  const at=x=>62+69*x;
  const y=x=>244-222*x;
  function mark(tag,attrs,content){
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
    if(content!==undefined)el.textContent=content;
    $("lines").append(el);
    return el;
  }
  function draw(){
    const broad=$("anchor").value==="possible";
    const name=$("frame").value+"-"+$("anchor").value;
    const rows=window.roleCounts[name];
    const hit=rows[current];
    const point=slots.indexOf(current);
    $("permalink").hash=name+"-"+current;
    $("lines").replaceChildren();
    $("details").replaceChildren();
    for(const f of [0,.25,.5,.75,1]){
      mark("line",{x1:62,x2:614,y1:y(f),y2:y(f),class:"grid"});
      mark("text",{x:52,y:y(f)+6,"text-anchor":"end"},(100*f)+"%");
    }
    mark("line",{x1:at(point),x2:at(point),y1:18,y2:248,class:"pin"});
    for(const [i,k] of slots.entries()){
      const a=rows[k],label=k==="all"?"All":k;
      mark("text",{x:at(i),y:273,"text-anchor":"middle",class:k===current?"selected":""},label);
      const tr=document.createElement("tr");
      if(k===current)tr.className="active";
      const th=document.createElement("th");th.scope="row";th.textContent=label;tr.append(th);
      for(const v of [num(a.lost),...weights.map(w=>pct(a[w]))]){
        const td=document.createElement("td");td.textContent=v;tr.append(td);
      }
      $("details").append(tr);
      controls[i].setAttribute("aria-pressed",String(k===current));
    }
    for(const [i,w] of weights.entries()){
      const points=slots.map((k,j)=>at(j)+","+y(rows[k][w])).join(" ");
      mark("polyline",{points,class:"trend t"+i});
      for(const [j,k] of slots.entries()){
        const c=mark("circle",{cx:at(j),cy:y(rows[k][w]),r:point===j?6:3.7,class:"dot t"+i});
        const title=document.createElementNS(c.namespaceURI,"title");title.textContent=pct(rows[k][w]);c.append(title);
      }
    }
    $("share").textContent=pct(hit.rate);
    $("session").textContent=pct(hit.equal_session);
    $("span").textContent=pct(hit.equal_span);
    $("k").textContent=current==="all"?"Full role history":current==="1"?"One user-role message":"Last "+current+" user-role messages";
    const total=num(hit.lost)+" of "+num(hit.eligible);
    $("meaning").textContent=total+(broad?" windows contained only tool results.":" windows missed the latest text-only message.");
    $("denom").textContent=num(hit.sessions)+" sessions and "+num(hit.spans)+" spans with an earlier candidate.";
    $("caption").textContent=num(hit.windows)+" proposal points. Only those with an earlier candidate enter the fractions.";
    $("totals").textContent="Share missing by weighting rule, over "+num(hit.eligible)+" comparable points";
    const absent=hit.no_anchor+hit.no_user;
    $("note").textContent=(absent?num(absent)+" points had no earlier candidate anywhere in the available history. ":"Every decision had an earlier candidate in the available history. ")+
      (hit.extra?"Searching back independently at each decision would inspect "+num(hit.extra)+" more user-role slots beyond this window.":"No additional slots were needed to find an available candidate.");
    $("roleStudy").hidden=false;
  }
  function deepLink(){
    const m=location.hash.match(/^#(alternating|excluded)-(possible|text)-(1|2|4|8|16|32|64|128|all)$/);
    if(m){$("frame").value=m[1];$("anchor").value=m[2];current=m[3];}
    draw();
  }
  for(const b of controls)b.addEventListener("click",()=>{current=b.dataset.slot;draw();});
  $("frame").addEventListener("change",draw);
  $("anchor").addEventListener("change",draw);
  window.addEventListener("hashchange",deepLink);
  deepLink();
})();
