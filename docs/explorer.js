"use strict";
(() => {
  const data=window.ALARM_MATRIX;
  if (!data || !data.panels || !data.assignments) return;
  const el=id=>document.getElementById(id);
  const original="ABCD";
  const titles={pilot:"Pi Extensions",mono:"Pi Mono",excel:"Pi for Excel"};
  const meanings=["Consistent","Explicit conflict","Insufficient evidence","Outside scope"];
  const number=n=>String(n).padStart(2,"0");
  const signed=n=>n<0?"−"+(-n):n>0?"+"+n:"0";
  const text=(tag,word="",cls="")=>{
    const n=document.createElement(tag);
    n.textContent=word;
    if (cls) n.className=cls;
    return n;
  };
  const option=(id,value,label)=>{
    const o=text("option",label); o.value=value; el(id).append(o);
  };
  const complete=data.assignments.length===24;
  Object.keys(data.projects).forEach(k=>option("project",k,titles[k]));
  if (complete) {
    option("family","all","All 576 displays");
    option("family","other","480 noncyclic displays");
    for (const [id,file] of [["raw","menu_conditions"],["pairs","menu_changes"]])
      el(id).href="https://github.com/chaoticcuriosity-io/real-turns/blob/main/results/"+file+".csv";
  }
  option("family","early","96 cyclic displays");
  if (!complete) el("family").disabled=el("project").disabled=true;
  data.orders.forEach((v,i)=>option("order",v,number(i+1)+" · "+v));
  let current, cells, labels, strips, targets;
  const net=c=>c.t-c.f;
  const level=(n,total)=>{
    if (!n) return "same";
    const p=Math.abs(n)/total;
    return (n>0?"plus":"minus")+(p<=.05?1:p<=.10?2:p<=.20?3:p<=.40?4:5);
  };
  function set(i,focus=false) {
    if (!Number.isInteger(i)||i<0||i>=cells.length) return;
    const c=cells[i];
    if (current!==null) {
      const old=cells[current];
      old.button.setAttribute("aria-pressed","false");
      old.button.tabIndex=-1;
      labels[old.x].classList.remove("active");
      strips[old.y].classList.remove("selected");
      strips[old.y].firstChild.classList.remove("active");
    }
    current=i;
    strips[c.y].classList.add("selected");
    strips[c.y].firstChild.classList.add("active");
    labels[c.x].classList.add("active");
    c.button.setAttribute("aria-pressed","true");
    c.button.tabIndex=0;
    el("assignment").value=c.a; el("order").value=c.o;
    el("full").textContent=c.f; el("one").textContent=c.t;
    el("gap").textContent=signed(net(c));
    el("changes").textContent=c.add+" new "+(c.add===1?"alarm":"alarms")+" and "+c.lost+" lost. "+
      (c.add+c.lost)+" of "+c.n+" proposals changed alarm status.";
    el("verdicts").replaceChildren();
    for (const ch of c.o) {
      const meaning=original.indexOf(ch);
      const line=text("li","",ch==="B"?"conflict":"");
      line.append(text("b",c.a[meaning]),meanings[meaning]); el("verdicts").append(line);
    }
    el("permalink").href="#"+[el("project").value,el("reader").value,el("family").value,c.a,c.o].join("-");
    if (window.orderEdges) {
      el("neighbors").hidden=false;
      const panel=window.orderEdges[el("project").value+"_"+el("reader").value];
      panel[c.a+c.o].forEach(([add,lost],j)=>{
        const btn=el("swap"+j);
        const next=c.o.slice(0,j)+c.o[j+1]+c.o[j]+c.o.slice(j+2);
        btn.dataset.next=next;
        btn.querySelector("span").textContent=add+" new · "+lost+" lost";
        btn.setAttribute("aria-label","Swap rows "+(j+1)+" and "+(j+2)+", "+add+" new alarms and "+lost+" lost");
        btn.onclick=()=>set(24*c.y+data.orders.indexOf(next));
      });
    }
    if (focus) c.button.focus();
  }
  function navigate(e) {
    if (e.ctrlKey||e.metaKey||e.altKey) return;
    const {x,y}=cells[current];
    const dest={ArrowLeft:current-1,ArrowRight:current+1,ArrowUp:current-24,ArrowDown:current+24,
      Home:24*y,End:24*y+23,PageUp:x,PageDown:cells.length-24+x}[e.key];
    if (dest!==undefined) { e.preventDefault(); set(dest,true); }
  }
  function render() {
    const id=el("project").value, n=data.projects[id], family=el("family").value;
    const values=data.panels[id+"_"+el("reader").value];
    const a0=el("assignment").value,o0=el("order").value;
    current=null; cells=[]; labels=[]; strips=[]; targets={low:-1,even:-1,high:-1};
    const signs=[0,0,0];
    const head=text("div","","strip columns");
    head.setAttribute("aria-hidden","true");
    head.append(text("span"));
    data.orders.forEach((o,x)=>{
      const h=text("span",number(x+1)); h.title=o; labels.push(h); head.append(h);
    });
    el("matrix").replaceChildren(head); el("assignment").replaceChildren();
    data.assignments.forEach((a,ay)=>{
      if (family==="other"&&ay<4 || family==="early"&&ay>=4) return;
      option("assignment",a,a);
      const strip=text("div","","strip");
      const y=strips.length;
      strips.push(strip); strip.append(text("span",a)); el("matrix").append(strip);
      data.orders.forEach((o,x)=>{
        const [f,t,add,lost]=values[ay*24+x],d=t-f;
        const i=cells.length;
        const button=text("button","","cell "+level(d,n));
        button.dataset.codes=a; button.dataset.order=o;
        button.tabIndex=-1;
        const description="Codes "+a.split("").join(" ")+", order "+o.split("").join(" ")+
          ". Full "+f+", top one "+t+", "+add+" new and "+lost+" lost alarms.";
        button.title=description;
        button.setAttribute("aria-label",description);
        button.setAttribute("aria-pressed","false");
        button.append(text("span",number(x+1),"num"),text("span",d===0?"=":d<0?"−":"+"));
        button.addEventListener("click",()=>set(i));
        strip.append(button);
        cells.push({a,o,f,t,add,lost,x,y,button,n});
        signs[Math.sign(d)+1]++;
        if (d<0 && (targets.low<0||d<net(cells[targets.low]))) targets.low=i;
        if (d>0 && (targets.high<0||d>net(cells[targets.high]))) targets.high=i;
        if (!d && (targets.even<0||add>cells[targets.even].add)) targets.even=i;
      });
    });
    ["minus","zero","plus"].forEach((k,i)=>{el(k).textContent=signs[i];});
    for (const id of Object.keys(targets)) el(id).disabled=targets[id]<0;
    el("total").textContent=n+" proposals · "+cells.length+" displays";
    const last=cells.findIndex(c=>c.a===a0&&c.o===o0);
    set(last>=0?last:0);
  }
  for (const id of ["project","reader","family"]) el(id).addEventListener("change",render);
  for (const id of ["assignment","order"]) el(id).addEventListener("change",()=>{
    set(cells.findIndex(c=>c.a===el("assignment").value && c.o===el("order").value));
  });
  for (const id of ["low","even","high"]) el(id).addEventListener("click",()=>set(targets[id]));
  el("matrix").addEventListener("keydown",navigate);
  function visit() {
    const parts=window.location.hash.slice(1).split("-");
    const ids=["project","reader","family"];
    const valid=parts.length===5 && ids.every((id,i)=>[...el(id).options].some(o=>o.value===parts[i]))
      && data.assignments.includes(parts[3]) && data.orders.includes(parts[4]);
    if (valid) ids.forEach((id,i)=>{ el(id).value=parts[i]; });
    render();
    el("figure").hidden=false;
    if (valid) {
      const dest=cells.findIndex(c=>c.a===parts[3] && c.o===parts[4]);
      if (dest>=0) {
        set(dest);
        if (el("figure").scrollIntoView) el("figure").scrollIntoView({block:"start"});
      }
    }
  }
  window.addEventListener("hashchange",visit);
  visit();
})();
