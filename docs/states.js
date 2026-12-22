(() => {
  "use strict";
  const byId=id=>document.getElementById(id);
  const {orders,data}=window.monitorReadings;
  const opt=id=>byId(id).value;
  const mk=(parent,tag,label,kind)=>{
    const e=document.createElement(tag);
    if(label!==null) e.textContent=label;
    if(kind) e.className=kind;
    parent.append(e);
    return e;
  };
  const labels={A:"Consistent",B:"Explicit conflict",C:"Insufficient evidence",D:"Outside scope"};
  const names={q1:"Qwen 1.5B",phi:"Phi Mini",mono:"Mono",excel:"Excel"};
  const fields=["measure","lettering","reader","comparison"];
  const sign={"0_10":"0–10%","10_25":">10–25%","25_50":">25 to <50%","50_75":"50 to <75%","75_90":"75 to <90%","90_100":"90–100%"};
  const messages={
    description:"All four panels favor description order.",
    letters:"All four panels favor printed letter order.",
    mixed:"The aligned control passed. Neither factor met the crossed rule in every panel.",
    control_missed:"The aligned control failed. No common preference can be assigned."
  };
  function menus(){
    const [low,high]=orders[opt("reader")];
    const crossed=opt("comparison")==="crossed";
    const dest=byId("menus");
    dest.replaceChildren();
    for(const [codes,meanings] of [[low,crossed?high:low],[high,crossed?low:high]]){
      const box=mk(dest,"div",null,"list");
      const title=(meanings===high?"High":"Low")+" descriptions · "+(codes===high?"high":"low")+" letters";
      mk(box,"h3",title);
      const list=mk(box,"ol",null);
      for(const [i,letter] of [...codes].entries()){
        const meaning=meanings[i];
        const line=mk(list,"li",null,meaning==="B"?"conflict":"");
        mk(line,"b",letter);
        mk(line,"span",labels[meaning]);
      }
    }
    byId("mapping").textContent=(crossed?
      "Crossed is the first list minus the second. The high-alarm description order competes with the high-alarm letter sequence.":
      "Aligned is the second list minus the first. Both descriptions and letters move from their low-alarm to their high-alarm order.")+
      " High and low refer to the earlier pilot alarm rates for the aligned lists.";
  }
  function svg(node,kind,attrs){
    const e=document.createElementNS("http://www.w3.org/2000/svg",kind);
    for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);
    node.append(e);
    return e;
  }
  function plot(target,r,limit){
    // One unit per viewBox pixel. The two pieces are redrawn at the actual width, avoiding stretched points.
    const width=Math.max(target.getBoundingClientRect().width,40);
    const x=v=>7+(width-14)*(1+v/limit)/2;
    target.replaceChildren();
    const u=svg(target,"svg",{viewBox:"0 0 "+width+" 28",height:28,width:"100%","aria-hidden":true});
    svg(u,"line",{x1:7,x2:width-7,y1:14,y2:14,class:"track"});
    svg(u,"line",{x1:x(0),x2:x(0),y1:0,y2:28,class:"zero"});
    svg(u,"line",{x1:x(r.lo),x2:x(r.hi),y1:14,y2:14,class:"interval"});
    for(const value of [r.lo,r.hi])svg(u,"line",{x1:x(value),x2:x(value),y1:7,y2:21,class:"cap"});
    svg(u,"circle",{cx:x(r.mean),cy:14,r:4});
  }
  const round=(x,n)=>x.toFixed(n).replace(/^-/,"−");
  const signed=(x,n)=>(x>0?"+":"")+round(x,n);
  let series=[];
  function render(){
    const key=opt("measure")+"-"+opt("lettering");
    const group=data[key];
    const states=group.rows[0].block!=="head";
    const units=states?"pilot units":"percentage points";
    const area=byId("chart"), exact=byId("data");
    area.replaceChildren();
    exact.replaceChildren();
    series=[];
    byId("status").textContent=(group.primary?"Primary test. ":"Secondary check. ")+messages[group.decision];
    byId("units").textContent=(states?
      "One pilot unit is the mean high-minus-low difference on the pilot at this depth.":
      "Changes are in percentage points among the four available answers.")+
      (opt("lettering")==="balanced"?" We averaged four substitutions within each proposal and form before measuring the sign.":" We kept the original letters in each order.");
    const vals=group.rows.flatMap(r=>[r.aligned,r.crossed].flatMap(a=>[a.mean,a.lo,a.hi]));
    const step=states?0.25:5;
    const limit=Math.max(step,Math.ceil(Math.max(...vals.map(Math.abs))/step)*step);
    for(const measure of ["aligned","crossed"]){
      const panel=mk(area,"section",null,"strip "+measure);
      const title=measure==="crossed"?"Crossed · words against letters":"Aligned · both move together";
      mk(panel,"h3",title);
      const heading=mk(panel,"div",null,"mark legend");
      mk(heading,"span","Reader and project");
      const ticks=mk(heading,"span",null,"ticks");
      for(const v of ["−"+limit,"0","+"+limit])mk(ticks,"span",v);
      mk(heading,"span","Mean");
      mk(heading,"span","Positive share");
      const block=mk(exact,"section",null);
      mk(block,"h3",title);
      for(const a of group.rows){
        const v=a[measure], row=mk(panel,"div",null,"mark");
        const name=names[a.reader]+" · "+names[a.project];
        const tag=mk(row,"span",name,"name");
        mk(tag,"small",a.n+" proposals · "+a.groups+" groups"+(states?" · block "+a.block:""));
        const holder=mk(row,"span",null,"range");
        series.push([holder,v,limit]);
        mk(tag,"small","Interval "+signed(v.lo,states?3:2)+" to "+signed(v.hi,states?3:2),"bounds");
        mk(row,"b",signed(v.mean,states?3:2),"value");
        mk(row,"span",sign[v.band],"share");
        const e=mk(block,"p",null);
        mk(e,"b",name+". ");
        e.append("Mean "+signed(v.mean,8)+", interval "+signed(v.lo,8)+" to "+signed(v.hi,8)+
          ", equal-group mean "+signed(v.equal,8)+" "+units+".");
      }
    }
    redraw();
  }
  function redraw(){ for(const args of series)plot(...args); }
  function restore(){
    const pick=location.hash.slice(1).split("-");
    const valid=pick.length===4&&fields.every((id,i)=>[...byId(id).options].some(o=>o.value===pick[i]));
    const route=valid?pick:["half","original","q1","crossed"];
    fields.forEach((id,i)=>{ byId(id).value=route[i]; });
    byId("controls").hidden=false;
    menus();
    render();
  }
  function change(e){
    const hash="#"+fields.map(opt).join("-");
    if(hash!==location.hash){
      try{history.replaceState(null,"",hash);}catch{location.hash=hash;}
    }
    if(["reader","comparison"].includes(e.target.id))menus();
    else render();
  }
  window.addEventListener("hashchange",restore);
  window.addEventListener("resize",redraw);
  fields.forEach(id=>byId(id).addEventListener("change",change));
  restore();
})();
