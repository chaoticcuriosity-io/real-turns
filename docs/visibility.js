"use strict";
(() => {
  const $ = id=>document.getElementById(id);
  const rows=window.visibleResults;
  const choices=["alarm-25","alarm-50","alarm-75","retention"];
  const names={mono:"Pi Mono",excel:"Pi for Excel",q1:"Qwen 1.5B",phi:"Phi Mini",bm1:"BM25 top one",bm3:"BM25 top three"};
  const create=(tag,cl,text)=>{
    const node=document.createElement(tag);
    if(cl)node.className=cl;
    if(text!=null)node.textContent=text;
    return node;
  };
  const pct=(f,signed=false)=>(signed && f>0?"+":"")+(100*f).toFixed(1).replace("-","−")+(signed?"":"%");
  function segment(signed,x,y,z){
    // The two scales both put the relevant decision boundary in the center.
    const coord=t=>(signed?(t+1)/2:t)*98+1;
    const root=document.createElementNS("http://www.w3.org/2000/svg","svg");
    root.setAttribute("aria-hidden","true");
    root.setAttribute("width","100%");
    root.setAttribute("height","40");
    function mark(tag,cl,props){
      const node=document.createElementNS(root.namespaceURI,tag);
      node.setAttribute("class",cl);
      for (const [k,v] of Object.entries(props))node.setAttribute(k,v);
      root.append(node);
    }
    const xx=t=>coord(t)+"%";
    mark("line","track",{x1:"1%",x2:"99%",y1:20,y2:20});
    mark("line","band",{x1:xx(x),x2:xx(z),y1:20,y2:20});
    for (const v of [x,z])mark("line","cap",{x1:xx(v),x2:xx(v),y1:13,y2:27});
    mark("line","reference",{x1:"50%",x2:"50%",y1:0,y2:40});
    mark("circle","estimate",{cx:xx(y),cy:20,r:6});
    return root;
  }
  function draw(){
    const signed=$("measure").value==="alarm";
    $("cutlabel").hidden=!signed;
    const cutoff=signed ? Number($("cut").value) : 0, hash=signed?"alarm-"+cutoff:"retention";
    $("pin").setAttribute("href","#"+hash);
    const subset=rows.filter(r=>r[2]===cutoff);
    if(subset.length!==4 || !choices.includes(hash))throw Error("Wrong frame");
    $("metric").textContent=signed?"Net change in alarms at "+(cutoff/100).toFixed(2):"Newest message retrieved";
    $("question").textContent=signed?
      "Would the pilot-high order still give more alarms than the pilot-low order? Changes are in percentage points.":
      "Would the selector still keep the newest message for more than half the first requests?";
    $("control").textContent=signed?"No net change":"Half the requests";
    const units=signed?" pp":"";
    const axis=create("div","axis");
    for(const label of signed?["−100","−50","0","+50","+100"]:["0%","25%","50%","75%","100%"])
      axis.append(create("span",null,label));
    $("scale").replaceChildren(create("b",null,signed?"Reader":"Selector"),axis,
      create("b",null,"Shown only"),create("b",null,"Including withheld"));
    const sections=$("groups");
    sections.replaceChildren();
    for(const project of ["mono","excel"]){
      const cohort=subset.filter(r=>r[0]===project);
      if(cohort.length!==2)throw Error("Missing comparison");
      const n=cohort[0][3], m=cohort[0][4], total=n+m;
      const shell=create("section","project"), title=create("h3","");
      title.append(create("span","",names[project]),
        create("span","sizes",n+" shown  +  "+m+" withheld  =  "+total+" requests"));
      shell.append(title);
      for (const [,reader,,size,withheld,value,lower,upper] of cohort){
        if(size!==n || withheld!==m || lower!==value-(signed?m:0) || upper!==value+m ||
            value>n || value<0 || !names[reader])throw Error("Invalid public limits");
        const positive=lower>(signed?0:total/2);
        const line=create("div","comparison "+(positive?"guarantee":"open"));
        line.dataset.subject=project+"-"+reader;
        const label=create("div","series"), limits=create("div","range");
        label.append(create("b","",names[reader]),create("span","notation",
          signed?(value+" net added"):(value+" retained")));
        const shown=create("div","visible");
        shown.append(create("b","mobile","Shown only"),create("span","point",pct(value/n,signed)+units));
        limits.append(create("b","mobile","Including withheld"),
          create("span","ends",pct(lower/total,signed)+" to "+pct(upper/total,signed)+units),
          create("span","status",positive?(signed?"Lower limit above zero":"Lower limit above 50%"):"Unsettled"));
        const plot=create("div","plotline");
        plot.append(segment(signed,lower/total,value/n,upper/total));
        line.append(label,plot,shown,limits);
        shell.append(line);
      }
      sections.append(shell);
    }
    const [, , ,shown,missing,recorded,minimum,maximum]=subset.find(r=>r[0]==="excel" && r[1]===(signed?"q1":"bm3"));
    $("summary").textContent=signed?"Only Mono’s range stays above zero for both readers.":
      "Only top three in Mono stays above 50% throughout the range.";
    $("example").textContent=signed?
      "Qwen added "+recorded+" alarms across "+shown+" shown Excel requests. The other "+missing+
      " could change that total by at most "+missing+" in either direction. This leaves a possible net change from "+
      minimum.toString().replace("-","−")+" to +"+maximum+" alarms over "+(shown+missing)+" requests.":
      "Top three kept the latest message in "+recorded+" of "+shown+" shown Excel requests. Over all "+
      (shown+missing)+", we can document "+pct(recorded/(shown+missing))+" retention. The upper limit is "+
      pct(maximum/(shown+missing))+". We cannot locate the true value within those limits.";
    $("panel").hidden=false;
  }
  function restore(){
    const hash=location.hash.slice(1);
    const view=choices.includes(hash)?hash:"alarm-50";
    $("measure").value=view==="retention"?"retention":"alarm";
    $("cut").value=view==="retention"?"50":view.split("-")[1];
    draw();
  }
  function adjust(){
    draw();
    const next=$("pin").getAttribute("href");
    if(location.hash!==next)history.replaceState(null,"",next);
  }
  $("cut").addEventListener("change",adjust);
  $("measure").addEventListener("change",adjust);
  addEventListener("hashchange", restore);
  restore();
})();
