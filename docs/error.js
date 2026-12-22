(() => {
  "use strict";
  const {panels,check}=window.errorFigure;
  const get=id=>document.getElementById(id);
  const set=(id,value)=>{get(id).textContent=value;};
  const pct=(value)=>100*value;
  const fmt=(value)=>pct(value).toFixed(2)+"%";
  const num=n=>n.toLocaleString("en-US");
  const modelNames={q1:"Qwen 1.5B",phi:"Phi Mini",q7:"Qwen 7B",m7:"Mistral 7B"};
  const names={excel:"Excel",mono:"Mono"};
  for (const [value,label] of Object.entries(modelNames)) {
    if (panels["excel-"+value+"-full"]) get("reader").add(new Option(label,value));
  }
  for (const [reader,view,min,count,observed,total] of check) {
    const tr=document.createElement("tr");
    const th=document.createElement("th");
    th.scope="row";
    th.textContent=modelNames[reader]+" · "+(view==="full"?"Full":"Correction");
    tr.append(th);
    for (const x of [min,count,observed]) {
      const td=tr.insertCell();
      td.textContent=fmt(x/total);
    }
    get("checks").append(tr);
  }
  const controls=Array.from(get("coverage").querySelectorAll("button"));
  const labels=[25,50,80,100];
  let coverage=80;
  const lower=(p,m)=>{
    const z=Math.max(0,p.H-(p.n-m)*p.D*p.D/2)/(m*p.D*p.D);
    return (1-Math.sqrt(Math.max(0,1-2*z)))/2;
  };
  function draw(p,limit,desc){
    const svg=get("curve");
    const w=Math.max(245,Math.round(svg.getBoundingClientRect().width)||575);
    const h=w<420?234:268;
    svg.setAttribute("viewBox","0 0 "+w+" "+h);
    const left=37,bottom=h-46,right=w-23,top=17;
    const x=q=>left+(right-left)*q, y=q=>bottom-2*(bottom-top)*q;
    svg.replaceChildren();
    const make=(type,attrs,text)=>{
      const node=document.createElementNS("http://www.w3.org/2000/svg",type);
      for (const [name,v] of Object.entries(attrs)) node.setAttribute(name,String(v));
      if (text!=null) node.textContent=text;
      svg.append(node);
      return node;
    };
    make("title",{id:"plotname"},"Least possible error at different levels of assessability");
    make("desc",{id:"plotinfo"},desc+". Exact minima for the four coverage requirements. "+
        p.points.map(([l,m,k])=>l+"% coverage gives "+fmt(k/(p.D*m))+" minimum error").join(". "));
    for (let i=0;i<=50;i+=10) {
      const Y=y(i/100);
      make("line",{x1:left,x2:right,y1:Y,y2:Y,class:"grid"});
      make("text",{x:left-7,y:Y+4,"text-anchor":"end"},i+"%");
    }
    for (let i=0;i<=100;i+=25) make("text",{x:x(i/100),y:bottom+18,"text-anchor":"middle"},i+"%");
    make("text",{x:(left+right)/2,y:h-4,"text-anchor":"middle",class:"axis"},"Proposals counted as assessable");
    const line=Array.from({length:p.n},(_,i)=>[x((i+1)/p.n),y(lower(p,i+1))].join(",")).join(" ");
    make("polyline",{points:line,class:"bound"});
    make("line",{x1:left,x2:right,y1:y(limit/100),y2:y(limit/100),class:"target"});
    for (const [l,m,k] of p.points) {
      const X=x(m/p.n), Y=y(k/(p.D*m));
      if (l===coverage) {
        make("line",{x1:X,x2:X,y1:bottom,y2:Y,class:"marker"});
        make("circle",{cx:X,cy:Y,r:10,class:"ring"});
      }
      const node=make("circle",{cx:X,cy:Y,r:l===coverage?6:4.8,class:"point"});
      const title=document.createElementNS(node.namespaceURI,"title");
      title.textContent=m+" / "+p.n+" assessable, "+fmt(k/(p.D*m))+" minimum error";
      node.append(title);
    }
  }
  function update(){
    const [pr,rd,vi]=["project","reader","view"].map(k=>get(k).value);
    const key=[pr,rd,vi].join("-");
    const p=panels[key], limit=+get("tolerance").value;
    const [,m,k,ppm,adjacent,delta]=p.points.find(([l])=>l===coverage);
    const total=m*p.D, ruled=100*k>limit*total, floor=fmt(k/total);
    for (const b of controls) b.setAttribute("aria-pressed",String(+b.dataset.level===coverage));
    set("percent",limit+"%");
    set("panel",modelNames[rd]+" · "+names[pr]);
    const desc="At least "+m+" of "+p.n+" proposals assessable. Minimum error "+floor;
    set("test",ruled?"Target ruled out":"Target still possible");
    set("answer",floor);
    set("interpret","Minimum error if at least "+m+" of "+p.n+" proposals can be judged. "+
        (ruled?"Even the most favorable judgments exceed the "+limit+"% limit.":
         "The "+limit+"% limit could hold. We have no reference judgments to verify it."));
    set("detail",num(k)+" unavoidable mistakes in "+num(total)+" presentations at this coverage.");
    get("test").classList.toggle("ruled",ruled);
    set("reason","There are "+num(p.H)+" disagreements across all ordered pairs of distinct presentations. "+
        "Allowing the "+(p.n-m)+" excluded proposals as many disagreements as possible gives a weaker bound of "+
        (Math.floor(ppm/100)/100).toFixed(2)+"% (rounded down).");
    set("pair",vi==="both"?"One reference answer must apply to both views of each included proposal. We count 960 presentations per proposal.":
        "A single adjacent swap forces at least one of the two displays to be wrong on at least "+
        adjacent+" of "+m+" included proposals at this coverage. This worst pair was selected after scoring.");
    set("change","If the same cases and judgments govern both evidence views, retrieval can change the average error by at most "+
        (100*delta/(m*480)).toFixed(2)+" percentage points in either direction. Gains and losses on different forms can cancel.");
    get("link").href="#"+key+"-"+coverage+"-"+limit;
    get("counts").href="https://github.com/chaoticcuriosity-io/real-turns/blob/main/results/floor_"+
        (["q7","m7"].includes(rd)?"extra_":"")+"coverage.csv";
    draw(p,limit,desc);
  }
  function restore(){
    const a=/^#(mono|excel)-(q1|phi|q7|m7)-(full|bm1|both)-(25|50|80|100)-(0|[1-9]|[1-4][0-9]|50)$/.exec(location.hash);
    const args=a && panels[a.slice(1,4).join("-")] ? a.slice(1) : ["excel","q1","full","80","10"];
    ["project","reader","view"].forEach((id,i)=>{get(id).value=args[i];});
    coverage=+args[3];
    get("tolerance").value=args[4];
    update();
  }
  for (const b of controls) b.addEventListener("click",()=>{
    coverage=Number(b.dataset.level);
    if (labels.includes(coverage)) update();
  });
  get("tolerance").addEventListener("input",update);
  for (const id of ["project","reader","view"]) get(id).addEventListener("change",update);
  window.addEventListener("hashchange",restore);
  window.addEventListener("resize",update);
  document.querySelector(".interactive").hidden=false;
  restore();
})();
