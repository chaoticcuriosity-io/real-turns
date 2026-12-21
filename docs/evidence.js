"use strict";
(() => {
  const data=window.TURN_COVERAGE;
  if (!data) return;
  const get=id=>document.getElementById(id);
  const project=()=>data[get("cohort").value];
  const policies={lexical:"BM25, skip",recency:"Latest + BM25",newest:"Newest first",prefix:"BM25, stop"};
  const limit=get("limit");
  const maximum=()=>Number(get("extent").value);
  const compact=()=>get("curve").clientWidth>0&&get("curve").clientWidth<540;
  let width=850;
  const x=i=>52+(width-67)*(i-1)/(maximum()-1);
  const y=n=>231-209*n/project().n;
  function mark(parent,type,props,title=""){
    const s=document.createElementNS("http://www.w3.org/2000/svg",type);
    for(const [k,v] of Object.entries(props)) s.setAttribute(k,v);
    if (title!=="") s.textContent=title;
    get(parent).append(s);
  }
  function row(area,k,fields){
    const tr=document.createElement("tr"),th=document.createElement("th");
    th.scope="row";th.textContent=policies[k];tr.append(th);
    for(const value of fields){
      const cell=document.createElement("td");cell.textContent=value;tr.append(cell);
    }
    get(area).append(tr);
  }
  function update(){
    const {n,policies:series}=project(),i=Number(limit.value);
    get("amount").value=i;
    limit.setAttribute("aria-valuetext",i+" tokens");
    get("cap").textContent="Selection at "+i+" tokens · "+n+" proposals";
    get("cursor").replaceChildren();
    get("current").replaceChildren();
    mark("cursor","line",{x1:x(i),x2:x(i),y1:12,y2:231});
    for(const k of Object.keys(policies)){
      const [latest,tokens,turns,any]=series[k][i-1];
      row("current",k,[latest,(turns/n).toFixed(2),(tokens/n).toFixed(1),n-any]);
      if(k!=="newest") mark("cursor","circle",{cx:x(i),cy:y(latest),r:5,class:k});
    }
    const all=series.lexical[i-1][4];
    get("whole").textContent="The full user history fits on "+all+" of "+n+" proposals at this cap.";
    for(const b of document.querySelectorAll("[data-cap]")) b.setAttribute("aria-pressed",String(Number(b.dataset.cap)===i));
  }
  function pairs(){
    const {pairs,policies:series,n}=project();
    const j=Number(get("double").value),lo=64*2**j,hi=2*lo;
    const [gain,loss]=pairs.lexical[j];
    get("step").textContent=n+" paired proposals · "+lo+" to "+hi+" user tokens";
    get("summary").textContent="BM25 with skipping kept the latest message on "+series.lexical[lo-1][0]+
      " proposals before and "+series.lexical[hi-1][0]+" after. It gained that message on "+gain+" and lost it on "+loss+".";
    get("paired").replaceChildren();
    for(const k of Object.keys(policies)) row("paired",k,pairs[k][j]);
  }
  function draw(){
    const {n,policies:series}=project(),end=maximum();
    width=compact()?540:850;
    get("curve").setAttribute("viewBox","0 0 "+width+" 265");
    get("grid").replaceChildren();get("lines").replaceChildren();
    get("population").textContent=n+" proposals · at least 3 user turns";
    limit.max=String(end);
    const levels=[0,Math.round(n/4),Math.round(n/2),Math.round(3*n/4),n];
    for(const v of levels){
      mark("grid","line",{x1:52,x2:width-15,y1:y(v),y2:y(v)});
      mark("grid","text",{x:42,y:y(v)+5,"text-anchor":"end"},v);
    }
    for(const k of [1,end/4,end/2,end*3/4,end]) mark("grid","text",
      {x:x(k),y:256,"text-anchor":k===end?"end":"middle"},k);
    for(const k of ["recency","prefix","lexical"]){
      let d="M52,"+y(series[k][0][0]);
      for(let i=2;i<=end;i++) d+="H"+x(i).toFixed(2)+"V"+y(series[k][i-1][0]).toFixed(2);
      mark("lines","path",{d,class:k});
    }
    update();
    pairs();
  }
  for (const k of ["cohort","extent"]) get(k).addEventListener("change",draw);
  get("double").addEventListener("change",pairs);
  limit.addEventListener("input",update);
  get("curve").addEventListener("click",e=>{
    const box=get("curve").getBoundingClientRect();
    const px=(e.clientX-box.left)/box.width*width;
    limit.value=Math.round(1+(maximum()-1)*(px-52)/(width-67));
    update();
  });
  for(const b of document.querySelectorAll("[data-cap]")) b.addEventListener("click",()=>{
    if (Number(b.dataset.cap)>maximum()){get("extent").value="512";draw();}
    limit.value=b.dataset.cap;update();
  });
  window.addEventListener("resize",()=>{ if(compact()!==(width===540)) draw(); });
  get("chart").hidden=false;
  draw();
})();
