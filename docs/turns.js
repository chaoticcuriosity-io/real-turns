(() => {
  "use strict";
  const data = window.turnMeasures;
  const $ = id=>document.getElementById(id);
  const inputs = ["policy","cohort","budget"].map($);
  const names = {mono:"Pi Mono",excel:"Pi for Excel",pi:"Pi Extensions",
    q1:"Qwen 1.5B",phi:"Phi Mini",q7:"Qwen 7B",m7:"Mistral 7B"};
  const readers = ["q1","phi","q7","m7"];
  const panels = {
    main:["mono","excel"].flatMap(p=>readers.slice(0,2).map(m=>[p,m])),
    larger:["mono","excel"].flatMap(p=>readers.slice(2).map(m=>[p,m])),
    pilot:readers.map(m=>["pi",m])
  };
  const element=(tag,text="",cls="")=>{
    const x=document.createElement(tag);
    x.textContent=text;
    if(cls)x.className=cls;
    return x;
  };
  const pct=x=>(100*x).toFixed(2)+"%";
  const signed=x=> (x<0?"−":x>0?"+":"")+Math.abs(100*x).toFixed(2);
  const scope=(key)=>{
    const peak=Math.max(...Object.values(data).map(d=>100*Math.abs(d[key])));
    return Math.max(1, Math.ceil(peak/(peak<=10?1:5))*(peak<=10?1:5));
  };
  const sizes=[scope("change"),scope("delta_share")];
  function axis(container,lim) {
    $(container).replaceChildren(...["−"+lim,"0","+"+lim].map(x=>element("span",x)));
  }
  function svg(tag,obj) {
    const x=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(obj))x.setAttribute(k,v);
    return x;
  }
  function mark(title,delta,lim,caption) {
    const tone=delta<0?"left":delta>0?"right":"center";
    const section=element("div","","mark");
    const plot=svg("svg",{viewBox:"0 0 400 15",preserveAspectRatio:"none","aria-hidden":"true",focusable:"false"});
    const offset=200*100*delta/lim;
    plot.append(svg("rect",{width:400,height:11,y:2,fill:"#edf1ee"}),
      svg("rect",{x:200+Math.min(0,offset),width:Math.abs(offset),height:11,y:2,class:tone}),
      svg("line",{x1:200,x2:200,y1:0,y2:15,stroke:"#415459","stroke-width":1.4,"vector-effect":"non-scaling-stroke"}));
    section.append(element("b",title,"part"),element("strong",signed(delta),tone),element("p",caption),plot,element("span","Scale −"+lim+" to +"+lim+" points","tick"));
    return section;
  }
  function entry(p,m,r) {
    const item=element("section","","entry"), label=element("div","","who");
    label.append(element("h3",names[p]),element("b",names[m]),element("span",r.n+" proposals · "+r.slots+" slots"));
    item.append(label,
      mark("Verdict scores",r.change,sizes[0],pct(r.first_tv)+" vs "+pct(r.second_tv)+" average"),
      mark("Review shortlist",r.delta_share,sizes[1],r.replaced+" displaced vs "+r.uniform.toFixed(2)+" average"));
    return item;
  }
  function details(p,m,r){
    const block=element("section");
    const interval=r.lower===null?"With "+r.groups+" linked groups the interval is withheld.":"The 98.75% grouped interval on the score difference is "+signed(r.lower)+" to "+signed(r.upper)+" points across "+r.groups+" groups.";
    block.append(element("h3",names[p]+" · "+names[m]),
      element("p","Of "+r.n+" proposals, "+r.closer+" were closer to full history, "+r.farther+" were farther and "+r.tied+" tied. "+interval),
      element("p","The selection kept "+r.overlap+" of "+r.slots+" full-history list members. Across every one-message choice, between "+r.minimum+" and "+r.maximum+" slots can change. The exact average, rounded here, is "+r.uniform.toFixed(4)+"."));
    return block;
  }
  function display(id) {
    const parts=id.split("-");
    if(parts.length!==3||inputs.some((e,i)=>![...e.options].some(opt=>opt.value===parts[i])))return display("bm1-main-20");
    const [sel,frame,quota]=parts;
    inputs.forEach((e,i)=>{e.value=parts[i];});
    const panelsHere=panels[frame].map(([p,m])=>[p,m,data[[sel,quota,p,m].join("-")]]);
    $("graph").replaceChildren(...panelsHere.map(x=>entry(...x)));
    $("breakdown").replaceChildren(...panelsHere.map(x=>details(...x)));
    const close=panelsHere.filter(x=>x[2].change<0).length;
    const retained=panelsHere.filter(x=>x[2].direction==="lower").length;
    const headline=["This rule was closer to the full-history scores in "+close+" of 4 comparisons and displaced fewer slots than the average single message in "+retained+" of 4."];
    if(sel==="bm1"&&frame==="main"){
      headline.push(quota==="20"?"Each prespecified test needs 4 of 4.":"The primary list test used a 20% quota.");
    }else{
      headline.push("This is a secondary comparison.");
    }
    $("summary").textContent=headline.join(" ");
    $("pin").href="#"+id;
    $("panel").hidden=false;
  }
  axis("taxis",sizes[0]); axis("laxis",sizes[1]);
  function route(){
    if(!["#method","#main","#arithmetic"].includes(location.hash)||$("panel").hidden)display(location.hash.slice(1));
  }
  for(const input of inputs)input.addEventListener("change",()=>{
    const key=inputs.map(x=>x.value).join("-");
    display(key);
    try{history.replaceState(null,"","#"+key);}catch{location.hash=key;}
  });
  window.addEventListener("hashchange",route);
  route();
})();
