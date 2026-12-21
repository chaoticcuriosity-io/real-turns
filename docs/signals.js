/* A fixed observation set. No event data or sampling. */
(() => {
  "use strict";
  const db=window.signalMix;
  const cross=db.ratio[0]/db.ratio[1];
  const by=id=>document.getElementById(id);
  const part=(type, name, content) => {
    const node=document.createElement(type);
    if(name) node.className=name;
    if(content!==undefined) node.textContent=content;
    return node;
  };
  const svg=(tag,attributes,text) => {
    const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attributes)) node.setAttribute(k,v);
    if(text!==undefined) node.textContent=text;
    return node;
  };
  function track(v,max) {
    const t=svg("svg",{class:"tracksvg",viewBox:"0 0 100 10",preserveAspectRatio:"none","aria-hidden":"true"});
    t.append(svg("rect",{width:100,height:10,fill:"#e9eeeb"}),
             svg("rect",{width:v/max*100,height:10,class:"bar"}));
    return t;
  }
  const names={error:"History",ask:"Ask-first",clock:"Clock",operation:"Operation",constant:"Uniform"};
  const count=v=>v.toFixed(2).replace(/\.00$/,"");
  const lineLabels={1:"156",5:"784",10:"1,568"};
  const chart=by("lines");
  const X=x=>43+80*x,Y=y=>237-y*7;
  const low="#00685c",high="#ad4320",muted="#52676c";
  const point=(model,key) => {
    const [fixed,n,m,k]=db.fixed[model][key];
    return fixed+k*m/n;
  };
  const total=(m,w)=>point(m,"remainder")+w*point(m,"action");
  const ranks=[...document.querySelectorAll("[data-p]")];
  const buttons=[...document.querySelectorAll("[data-w]")];
  function grid(p){
    document.querySelectorAll("#grid .values").forEach(x=>x.remove());
    ranks.forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.p===p)));
    by("places").textContent=lineLabels[p]+" places";
    const data=db.cells[p];
    for(const [m,label] of Object.entries(names)){
      const row=part("div","metric values "+(m==="error"?"history":m));
      row.setAttribute("role","row");
      const a=part("div","",label);
      a.setAttribute("role","rowheader");row.append(a);
      for(const key of ["any","action"]){
        const [v,l,h]=data[m][key];
        const cell=part("div","cell");
        cell.setAttribute("role","cell");
        const caption=count(v)+", possible range "+l+" to "+h;
        cell.title=caption;
        cell.setAttribute("aria-label",caption);
        cell.append(track(v,20),part("strong","",count(v)));row.append(cell);
      }
      by("grid").append(row);
    }
    const d=data.ask.any[0]-data.error.any[0],e=data.error.action[0]-data.ask.action[0];
    by("reading").textContent=(d>0?"Ask-first":"History")+" captures "+count(Math.abs(d))+
      " more signals on average. "+(e>0?"Counting file or shell signals alone, History captures "+count(e)+" more.":"Neither catches a file or shell signal.")+
      " Ask-first can capture "+data.ask.any[1]+" to "+data.ask.any[2]+" total signals depending on ties.";
  }
  function axis(){
    for(let i=0;i<=30;i+=5) {
      chart.append(svg("line",{x1:X(0),x2:X(5),y1:Y(i),y2:Y(i),stroke:"#d7e1db"}));
      chart.append(svg("text",{x:33,y:Y(i)+5,"text-anchor":"end"},i));
    }
    for(let i=0;i<=5;i++)chart.append(svg("text",{x:X(i),y:258,"text-anchor":"middle"},i+"×"));
    chart.append(svg("text",{x:43,y:16,class:"axis"},"Expected points"),
                 svg("text",{x:243,y:280,class:"axis","text-anchor":"middle"},"Weight per file or shell signal"));
    chart.append(svg("line",{x1:X(cross),x2:X(cross),y1:Y(30),y2:Y(0),"stroke-dasharray":"4 5",stroke:muted}));
    for(const [m,color] of [["error",low],["ask",high]]){
      chart.append(svg("line",{x1:X(0),x2:X(5),y1:Y(total(m,0)),y2:Y(total(m,5)),stroke:color,"stroke-width":3.2}));
    }
    chart.append(svg("circle",{cx:X(cross),cy:Y(total("error",cross)),r:5,stroke:muted,fill:"white","stroke-width":2}));
    chart.append(svg("g",{id:"cursor"}));
  }
  function weight(raw){
    const w=raw==="tie"?cross:Number(raw);
    const a=total("ask",w),h=total("error",w);
    const equal=Math.abs(a-h)<1e-10;
    by("multiple").textContent=w.toFixed(2)+"×";
    by("ratio").value=Math.round(w*100);
    by("ratio").setAttribute("aria-valuetext",equal?"Break-even at approximately 2.75 times":w.toFixed(2)+" times");
    buttons.forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.w===String(raw))));
    by("history").textContent=h.toFixed(2);
    by("ask").textContent=a.toFixed(2);
    const diff=Math.abs(h-a);
    const delta=diff<.01?"less than 0.01":diff.toFixed(2);
    by("weightreading").textContent=(equal?"Both have the same expected score.":
       (h>a?"History":"Ask-first")+" leads by "+delta+" expected points.")+
       " Depending on ties, Ask-first can score from 16 to "+count(19+21*w)+".";
    by("cursor").replaceChildren(svg("line",{x1:X(w),x2:X(w),y1:Y(30),y2:Y(0),stroke:"#192f37","stroke-opacity":.65}),
       svg("circle",{cx:X(w),cy:Y(h),r:7,stroke:"white",fill:low,"stroke-width":2}),
       svg("rect",{x:X(w)-5.5,y:Y(a)-5.5,width:11,height:11,stroke:"white",fill:high,"stroke-width":2}));
  }
  const ordered={ask:"Ask-first",constant:"All tied",action_only:"File/shell first"};
  for(const [key,name] of Object.entries(ordered)){
    const line=part("div"), v=db.controls[key][1]*100;
    line.append(part("span","",name),track(v,100),part("strong","",v.toFixed(2)+"%"));
    by("odds").append(line);
  }
  let current=5,ratio=1;
  function sync(){
    history.replaceState(null,"","#share-"+current+"-"+ratio);
  }
  function read(){
    const m=location.hash.match(/^#share-(1|5|10)-(tie|[0-5](?:\.\d{1,2})?)$/);
    if(m&&(m[2]==="tie"||+m[2]<=5)){
      current=+m[1];ratio=m[2]==="tie"?"tie":+m[2];
    }
    grid(current);
    weight(ratio);
  }
  ranks.forEach(b=>b.addEventListener("click",()=>{current=+b.dataset.p; grid(current);sync();}));
  buttons.forEach(b=>b.addEventListener("click",()=>{
    ratio=b.dataset.w==="tie"?"tie":+b.dataset.w;weight(ratio);sync();
  }));
  by("ratio").addEventListener("input",e=>{ratio=Number(e.target.value)/100;weight(ratio);sync();});
  window.addEventListener("hashchange",read);
  axis();read();
})();
