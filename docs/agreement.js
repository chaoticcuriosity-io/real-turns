(() => {
  "use strict";
  const data=window.agreementFigure;
  const get=id=>document.getElementById(id);
  const views=["earlier","latest","full"];
  const families=["single","alphabetical","cyclic","balanced"];
  const names={direction:"Length direction",other:"Length direction, second sample",structure:"Sentences or paragraphs"};
  const conditions={
    single:"All 24 orders and 24 letter assignments. Each reader answers once per form.",
    alphabetical:"Letters always appear from A to D. Each order of verdict meanings appears once.",
    cyclic:"Four rotations of the letter assignment are each paired with 24 orders.",
    balanced:"Each reader averages four sets of scores before deciding. The shared condition pairs identical schedules."
  };
  const categories=["same_definite","opposite","one","both_withhold"];
  const legend=[...document.querySelectorAll(".legend li")].map(el=>el.textContent);
  const nice=n=>n.toLocaleString("en-US");
  const pct=(x,total)=>(100*x/total).toFixed(2)+"%";
  const change=x=>(x>0?"+":x<0?"−":"")+Math.abs(x).toFixed(x && Math.abs(x)<0.01?3:2);
  const element=(tag,cls,content)=>{
    const node=document.createElement(tag);
    if(cls)node.className=cls;
    if(content!==undefined)node.textContent=content;
    return node;
  };
  const svg=(name,attrs)=>{
    const node=document.createElementNS("http://www.w3.org/2000/svg",name);
    Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));
    return node;
  };
  const filled=(values)=>{
    const label=categories.map((key,i)=>legend[i]+" "+pct(values[key],values.total)).join(", ");
    const graphic=svg("svg",{viewBox:"0 0 1000 20",preserveAspectRatio:"none",role:"img","aria-label":label});
    let start=0;
    categories.forEach((key,i)=>{
      const width=values[key]*1000/values.total;
      const rect=svg("rect",{x:start,y:0,width,height:20,class:"seg"+i});
      const title=svg("title",{});
      title.textContent=legend[i]+" · "+nice(values[key])+" / "+nice(values.total);
      rect.append(title);
      graphic.append(rect);
      start+=width;
    });
    return graphic;
  };
  function panel(r,missing){
    const card=element("div","sample"), heading=element("div","headline");
    const title=element("h3","",names[r.name]);
    title.append(element("span","size",r.n+" conversations · "+r.groups+" groups"));
    const contrast=element("div","contrast",change(r.gap)+" pp");
    if(r.interval)contrast.append(element("span","ci",r.interval.map(change).join(" to ")));
    heading.append(title,contrast);
    card.append(heading);
    const exact=element("div","countblock");
    exact.append(element("h3","",names[r.name]));
    for(const key of ["shared","independent"]){
      const a=r[key], row=element("div","measure");
      const label=key==="shared"?"Shared":"Independent";
      row.append(element("span","tag",label),filled(a),element("strong","rate",pct(a.same_definite,a.total)));
      card.append(row);
      const count=element("p");
      count.append(element("strong","",label+" · "+nice(a.total)+" pairings"));
      count.append(document.createTextNode(". "+categories.map((k,i)=>nice(a[k])+" "+legend[i].toLowerCase()).join(", ")+". Both explicitly identified an absent request in "+nice(a.both_absent)+"."));
      exact.append(count);
    }
    if(missing)exact.append(element("p","fine","Both readers agreed on the same definite judgment across every possible pairing in "+r.always+" of "+r.n+" conversations."));
    get("range").append(card);
    get("counts").append(exact);
  }
  function render(){
    const parts=location.hash.slice(1).split("-");
    const valid=parts.length===2&&views.includes(parts[0])&&families.includes(parts[1]);
    const [view,design]=valid?parts:["earlier","single"];
    const missing=view==="earlier", primary=missing&&design==="single";
    for(const k of views)get(k).setAttribute("aria-pressed",String(k===view));
    get("design").value=design;
    get("question").textContent=missing?"Same verdict without the correction":"Same verdict with the correction";
    get("setting").textContent=conditions[design]+" Rates show how often both chose “met” or both chose “missed.”";
    const rows=data[view+"-"+design];
    get("range").replaceChildren();
    get("counts").replaceChildren();
    rows.forEach(r=>panel(r,missing));
    const description=missing?"The correction was hidden in both prompts.":"The target message was visible. These rates measure agreement only.";
    get("interpretation").textContent="The change is shared minus independent in percentage points (pp). "+
      (primary?"The reported ranges are 98⅓% intervals from resampling whole storage groups. ":"This is a secondary comparison. ")+description;
    get("units").textContent="Rates use "+nice(rows[0].forms)+" shared or "+nice(rows[0].forms**2)+" independently paired "+
      (design==="balanced"?"schedules":"forms")+" per conversation. Every pairing uses existing judgments on the same conversation.";
    get("interactive").hidden=false;
  }
  function choose(v,d){
    const next="#"+v+"-"+d;
    if(location.hash!==next)location.hash=next;
    render();
  }
  views.forEach(v=>get(v).addEventListener("click",()=>choose(v,get("design").value)));
  get("design").addEventListener("change",()=>choose(views.find(k=>get(k).getAttribute("aria-pressed")==="true"),get("design").value));
  window.addEventListener("hashchange",render);
  render();
})();
