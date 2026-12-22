"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const fixed=(n,d=2)=>n.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
  const percent=(a,b)=>Math.abs(a-b)<1e-9 ? "0.0%" : (b>a?"+":"−")+fixed(Math.abs(100*(b-a)/a),1)+"%";
  const methods=[["raw","Original"],["separate","Separate"],["joint","Joint"]];
  const titles=["Full history","One retrieved turn","Change between views"];
  const rows=window.PAIRED_MEASURES;
  const data=new Map(rows.map(r=>[r.key,r]));
  const controls=["frame","reader","calls","fold"];
  const unique=[...new Set(rows.map(r=>r.reader))];
  for(const [id,label] of [["q7","Qwen 7B"],["m7","Mistral 7B"]]) {
    if(unique.includes(id)) $("reader").add(new Option(label,id));
  }
  const text=(tag,label,klass)=>{
    const n=document.createElement(tag);
    n.textContent=label;
    if(klass) n.className=klass;
    return n;
  };
  const bar=(a,max)=>{
    const ns="http://www.w3.org/2000/svg";
    const svg=document.createElementNS(ns,"svg");
    svg.setAttribute("viewBox","0 0 100 10");
    svg.setAttribute("preserveAspectRatio","none");
    svg.setAttribute("aria-hidden","true");
    const rect=document.createElementNS(ns,"rect");
    rect.setAttribute("width",String(max?100*a/max:0));
    rect.setAttribute("height","10");
    svg.append(rect);
    return svg;
  };
  function paint(r){
    const E=r.error, a=E.raw, b=E.separate, d=E.joint;
    $("sample").textContent=r.n+" recorded proposals · "+r.pairs.toLocaleString("en-US")+
      " matched comparisons, including repeated observations · "+(r.fold?"Display block "+r.fold:"Five display blocks");
    $("headline").textContent=percent(a[2],b[2]);
    $("explain").textContent="With separate adjustments, the error of the change "+(b[2]>a[2]?"rises":"falls")+
      " from "+fixed(a[2])+" to "+fixed(b[2])+" squared percentage points.";
    $("other").textContent="Full-history error changes by "+percent(a[0],b[0])+
      " and retrieved-view error by "+percent(a[1],b[1])+".";
    const m=document.getElementById("panels");
    m.replaceChildren();
    const max=Math.max(...methods.flatMap(([key])=>E[key].slice(0,3)));
    titles.forEach((title,i)=>{
      const p=document.createElement("div");
      p.append(text("h3",title));
      for(const [code,name] of methods){
        const box=text("div","",code);
        const h=text("p",name);
        h.append(text("strong",fixed(E[code][i])));
        box.append(h,bar(E[code][i],max));
        p.append(box);
      }
      m.append(p);
    });
    const tbody=$("arithmetic");
    tbody.replaceChildren();
    for (const [code,name] of methods){
      const z=E[code], tr=document.createElement("tr");
      const th=text("th",name);
      th.scope="row";
      tr.append(th,text("td",fixed(z[0]+z[1])),text("td",fixed(z[3])),text("td",fixed(z[2])));
      tbody.append(tr);
    }
    const movement=(delta)=>Math.abs(delta)<1e-9?"stays flat":(delta<0?"falls":"rises")+" by "+fixed(Math.abs(delta));
    $("balance").textContent="With separate adjustments the sum "+movement(b[0]+b[1]-a[0]-a[1])+
      ". The subtracted term "+movement(b[3]-a[3])+". After both changes, the error of the difference "+movement(b[2]-a[2])+".";
    $("limits").textContent="Compared with the original, joint estimation changes full-history error by "+
      percent(a[0],d[0])+" and retrieved-view error by "+percent(a[1],d[1])+
      ". It moves the midpoint back to a boundary for "+fixed(100*r.bounded/r.pairs,2)+"% of the matched pairs.";
    $("figure").hidden=false;
  }
  const fromControls=()=>controls.map(k=>$(k).value).join("-");
  function change(){
    const key=fromControls();
    const r=data.get(key);
    if(!r)return;
    paint(r);
    try{history.replaceState(null,"","#"+key);}catch{/* Local file readers may disable history. */}
  }
  function restore(){
    const row=data.get(location.hash.slice(1))||data.get("mono-q1-1-0");
    for(const k of controls)$(k).value=String(row[k]);
    paint(row);
  }
  controls.forEach(k=>$(k).addEventListener("change",change));
  window.addEventListener("hashchange",restore);
  restore();
})();
