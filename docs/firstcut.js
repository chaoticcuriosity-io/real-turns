(() => {
  "use strict";
  const data=window.thresholdFigure;
  const get=id=>document.getElementById(id);
  const names=["clock","full","recent","error"];
  const labels={
    clock:["Clock","Operation and step"],
    full:["Full","All earlier messages"],
    recent:["Recent","Newest two"],
    error:["Error","Text and error first"]
  };
  const modes=["advance","rotation","hindsight"];
  const fmt=x=>x.toLocaleString("en-US",{maximumFractionDigits:1});
  const pct=(x,n)=>((100*x/n).toFixed(2)).replace(/\.00$/,"")+"%";
  function node(tag,text,cls){
    const el=document.createElement(tag);
    if(text!==undefined)el.textContent=text;
    if(cls)el.className=cls;
    return el;
  }
  function svg(tag,attrs){
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
    return el;
  }
  function axis(value,scale,span){
    const chart=svg("svg",{viewBox:"0 0 1000 12",preserveAspectRatio:"none","class":"axis","aria-hidden":"true"});
    const place=v=>1000*v/scale;
    chart.append(svg("rect",{x:0,y:0,width:1000,height:12,"class":"base"}));
    if(span){
      const [low,high]=span;
      chart.append(svg("rect",{x:place(low),y:0,width:place(high-low),height:12,"class":"span"}));
      chart.append(svg("line",{x1:place(value),x2:place(value),y1:-2,y2:14,"class":"line"}));
    }else{
      chart.append(svg("rect",{x:0,y:0,width:place(value),height:12,"class":"observed"}));
    }
    return chart;
  }
  function measure(kind,stats,rotate){
    const volume=kind==="flags";
    const scale=volume?data.total:data.marked;
    const key=volume?"flags":"hits";
    const value=rotate?stats[key+"_median"]:stats[volume?"flags":"captured"];
    const extent=rotate?[stats[key+"_min"],stats[key+"_max"]]:null;
    const detail=rotate?extent.map(fmt).join("–"):volume?fmt(stats.bypassed)+" left out":stats.missed+" missed";
    const number=fmt(value)+(volume&&!rotate?" · "+pct(value,scale):"");
    const section=node("div",undefined,kind);
    const bounds=node("div",number,"val");
    bounds.append(node("small",detail));
    const description=(volume?"Flagged":"Captured")+" of "+fmt(scale);
    section.append(node("div",description,"measure"),bounds,axis(value,scale,extent));
    section.setAttribute("role","img");
    section.setAttribute("aria-label",description+". "+(rotate?"Median "+fmt(value)+", range "+detail:number+", "+detail));
    return section;
  }
  function figure(which,mode,choice,goal){
    const k=which+"_"+(choice==="own"||which==="clock"?which:"full");
    const stats=mode==="hindsight"?data.hindsight[goal][which]:data.policies[k];
    const row=node("div",undefined,"cols comparison");
    row.id="view-"+which;
    const [name,note]=labels[which];
    const title=node("h3",name);
    title.append(node("small",note));
    row.append(title,measure("flags",stats,mode==="rotation"),measure("markers",stats,mode==="rotation"));
    return row;
  }

  let mode="advance",choice="shared",goal="40";
  function render(){
    const rotation=mode==="rotation",retro=mode==="hindsight",own=choice==="own";
    modes.forEach(m=>get(m).setAttribute("aria-pressed",String(mode===m)));
    get("cutcontrols").hidden=retro;
    get("targetcontrols").hidden=!retro;
    get("cut").value=choice;
    get("goal").value=goal;
    get("viewlink").setAttribute("href","#"+mode+"-"+(retro?goal:choice));
    const answer=key=>data.policies[key+"_"+(own?key:"full")];
    const pair=key=>data.differences[key+"_"+(own?key:"full")];
    const full=data.policies.full_full;
    let title,description,summary,detail;
    if(retro){
      const {full:f,recent:r,clock:c,error:e}=data.hindsight[goal];
      title="Minimum flags to capture at least "+goal+" markers";
      description="Here the analyst sees the test results and sets a separate cutoff for each view. Every proposal tied at the cutoff is included, so a rule may capture more than the selected minimum.";
      summary="Recent needs "+fmt(r.flags-f.flags)+" more flags than Full to meet this target.";
      detail="At the same target, Clock leaves "+fmt(c.bypassed)+" proposals out and Error leaves "+fmt(e.bypassed)+" out. These are limits with hindsight, unavailable at decision time.";
    }else if(rotation){
      const r=pair("recent"),e=pair("error");
      title="How much depends on the split?";
      description="The 44 configurations vary which groups fit the model and which set its cutoff. All use the same test proposals. "+(own?"Each short view now has its own cutoff.":"Both short views use the Full cutoff.");
      summary="Recent increased the number flagged in "+r.flags_more+" of 44 splits, with a median paired change of +"+fmt(r.flags_median)+".";
      detail=own?"Error flagged fewer proposals without reducing marker capture in "+e.reduction+" splits. It captured fewer markers than Full in "+e.hits_less+". The configurations overlap.":"Recent flagged every proposal in just "+answer("recent").all_points+" split. It flagged at least 99% and more than Full in "+r.high_more+" splits. That failed the planned majority test.";
    }else{
      const r=answer("recent"),e=answer("error");
      title=own?"Each view uses a separate cutoff":"Keep the cutoff and change the window";
      description=own?"The cutoffs for Recent and Error now use scores from those same windows on separate calibration data. Neither model weights nor test proposals changed.":"On the original split, Full sets the cutoff for both shorter windows. Clock uses its own. No test outcomes set these thresholds.";
      summary=own?"Recalibrated Recent adds "+fmt(r.flags-full.flags)+" flags and misses "+r.missed+" markers compared with Full.":"Recent flags every proposal. The "+fmt(r.flags-full.flags)+" extra flags add no markers.";
      detail=own?"Error flags "+fmt(full.flags-e.flags)+" fewer than Full and retains all "+e.captured+" markers. The paired uncertainty interval includes no improvement.":"This happened on one of 44 splits. Check the other splits before interpreting the original count as a typical outcome.";
    }
    get("heading").textContent=title;
    get("definition").textContent=description;
    get("summary").textContent=summary;
    get("detail").textContent=detail;
    get("reviewlabel").textContent="Flagged of "+fmt(data.total);
    get("markerlabel").textContent="Captured of "+data.marked;
    get("comparisons").replaceChildren(...names.map(x=>figure(x,mode,choice,goal)));
    get("legend").textContent=rotation?
      "Vertical marks show medians. Shaded bands show the full range, from minimum to maximum. Each scale runs from zero to its stated total. Paired changes use differences within each split.":
      "Teal shows the share of proposals flagged. Rust shows the share of first markers captured. Both scales run from zero to 100%.";
    get("explorer").hidden=false;
  }
  function loadHash(){
    const bits=/^#(advance|rotation)-(shared|own)$|^#(hindsight)-(20|32|36|38|39|40)$/.exec(location.hash);
    mode=bits?(bits[1]||bits[3]):"advance";
    choice=bits&&bits[2]?bits[2]:"shared";
    goal=bits&&bits[4]?bits[4]:"40";
    render();
  }
  function refresh(){
    render();
    const next=get("viewlink").getAttribute("href");
    if(location.hash!==next){
      try{history.replaceState(null,"",next);}catch{location.hash=next;}
    }
  }
  for(const name of modes)get(name).addEventListener("click",()=>{mode=name;refresh();});
  get("cut").addEventListener("change",e=>{choice=e.target.value;refresh();});
  get("goal").addEventListener("change",e=>{goal=e.target.value;refresh();});
  for(const a of document.querySelectorAll('.notes a[href^="#"]')){
    a.addEventListener("click",()=>{
      setTimeout(()=>{
        get(mode).focus({preventScroll:true});
        document.querySelector(".options").scrollIntoView();
      },0);
    });
  }
  window.addEventListener("hashchange",loadHash);
  loadHash();
})();
