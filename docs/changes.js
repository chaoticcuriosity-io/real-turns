"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const values=window.changeData;
  const projects=["mono_q1","excel_q1","mono_phi","excel_phi","pilot_q1","pilot_phi"];
  const names={mono:"Pi Mono",excel:"Pi for Excel",pilot:"Pi Extensions",q1:"Qwen 1.5B",phi:"Phi Mini"};
  const fmt=n=>n.toLocaleString("en-US");
  const pct=n=>(100*n).toFixed(2)+"%";
  const signed=n=>(n>0?"+":n<0?"−":"")+(100*Math.abs(n)).toFixed(2);
  const make=(type,cls="",content="")=>{
    const node=document.createElement(type);
    node.className=cls;
    node.textContent=content;
    return node;
  };
  const svg=(parent,tag,attributes)=>{
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for (const [k,v] of Object.entries(attributes)) el.setAttribute(k,String(v));
    parent.append(el);
    return el;
  };
  function bar(parent,name,value,cls) {
    const band=make("div","band "+cls);
    band.append(make("span","mini",name));
    const line=svg(band,"svg",{viewBox:"0 0 400 14",preserveAspectRatio:"none","aria-hidden":true});
    svg(line,"rect",{width:400,height:14,class:"track"});
    svg(line,"rect",{width:value*400,height:14,class:"activeBar"});
    band.append(make("b","",pct(value)));
    parent.append(band);
  }
  function results(key,point) {
    const [project,reader]=key.split("_");
    const label=names[project]+" · "+names[reader];
    const d=point.display/point.displayTotal, e=point.evidence/point.evidenceTotal, gap=d-e;
    const row=make("article","comparison"); row.dataset.panel=key;
    const info=make("div","study");
    info.append(make("h2","",label),make("span","",point.n+" proposals · "+point.groups+" groups"));
    const marks=make("div","measures");
    bar(marks,"Display",d,"display");
    bar(marks,"Evidence",e,"evidence");
    const effect=make("div","gapResult");
    const gapTitle=make("div","difference");
    const sign=gap>0?"warm":gap<0?"cool":"neutral";
    gapTitle.append(make("b",sign,signed(gap)+" pp"));
    if (point.low!==null)
      gapTitle.append(make("small","",signed(point.low)+" to "+signed(point.high)));
    else
      gapTitle.append(make("small","","Descriptive only"));
    effect.append(gapTitle);
    const g=svg(effect,"svg",{viewBox:"0 0 300 22",preserveAspectRatio:"none","aria-hidden":true});
    // Common domain -50 to +50 percentage points. The midpoint marks no change.
    const pos=v=>150+300*v;
    svg(g,"line",{x1:0,x2:300,y1:11,y2:11,class:"guide"});
    if (point.low!==null) svg(g,"rect",{x:pos(point.low),width:pos(point.high)-pos(point.low),y:4,height:14,class:"interval"});
    svg(g,"line",{x1:150,x2:150,y1:0,y2:22,class:"zero"});
    svg(g,"line",{x1:pos(gap),x2:pos(gap),y1:3,y2:19,class:"estimate "+sign});
    row.append(info,marks,effect);
    $(project==="pilot"?"pilotRows":"projectRows").append(row);
    const detail=make("div","countRow");
    detail.append(make("b","",label),make("span","","Display "+fmt(point.display)+" / "+fmt(point.displayTotal)),
      make("span","","Evidence "+fmt(point.evidence)+" / "+fmt(point.evidenceTotal)),
      make("span","",point.higher+" higher · "+point.equal+" equal · "+(point.n-point.higher-point.equal)+" lower"));
    $("allCounts").append(detail);
    return gap;
  }
  function draw() {
    const family=$("start").value;
    const wide=$("edit").querySelector('[value="wide"]');
    wide.disabled=family==="canonical";
    if (wide.disabled&&$("edit").value==="wide") $("edit").value="any";
    const mode=$("edit").value;
    const key=family+"-"+mode;
    $("permalink").href="#"+key;
    for (const id of ["projectRows","pilotRows","allCounts"]) $(id).replaceChildren();
    const gaps=projects.map(k=>results(k,values[key][k])).slice(0,4);
    const larger=gaps.filter(v=>v>0).length;
    const both=family==="new"&&(mode==="wide"||mode==="any");
    const includes=projects.slice(0,4).filter(k=>values[key][k].low<=0&&values[key][k].high>=0).length;
    $("notice").textContent="Changing the display flips more alarms in "+larger+" of 4 transfer comparisons. "+
      (both?(includes===0?"All four intervals exclude zero.":includes+" intervals include zero."):"These are secondary comparisons.")+
      " The bars run from 0 to 100%. A positive gap means the display changes more alarms. The center tick marks zero.";
    $("scope").textContent=(mode==="wide"?"Each pair of different displays is counted in both directions. The evidence comparison counts each starting display once.":"Each permitted swap contributes a matched pair of comparisons. The same evidence change is counted once per swap from that display.")+
       " Counts are disagreements divided by comparisons. The last column compares the two fractions separately on each proposal. Higher means more changes under the display edit.";
    $("experiment").hidden=false;
  }
  function visit() {
    const key=location.hash.slice(1);
    const good=Object.hasOwn(values,key);
    const [family,mode]=(good?key:"new-any").split("-");
    $("start").value=family; $("edit").value=mode; draw();
  }
  for (const id of ["start","edit"]) $(id).addEventListener("change",draw);
  window.addEventListener("hashchange",visit);
  visit();
})();
