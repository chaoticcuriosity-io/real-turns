(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const dataset = window.citationCounts;
  const models = ["Qwen2.5 32B","Llama 3.1 70B"];
  const ns = "http://www.w3.org/2000/svg";
  const project = byId("project");
  const outputs = ["positions","stability","authority"].map(byId);
  const create = (tag, parent, text, style) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (style) el.className = style;
    parent.append(el);
    return el;
  };
  const bar = (parent, n, parts) => {
    const svg = document.createElementNS(ns,"svg");
    svg.setAttribute("viewBox","0 0 "+n+" 10");
    svg.setAttribute("preserveAspectRatio","none");
    svg.setAttribute("aria-hidden","true");
    if (parts.length>1) svg.classList.add("whole");
    parent.append(svg);
    const paint = (offset, amount, color) => {
      const rect = document.createElementNS(ns,"rect");
      Object.entries({x:offset,y:0,width:amount,height:10,class:color}).forEach(([k,v]) => rect.setAttribute(k,v));
      svg.append(rect);
    };
    paint(0,n,"track");
    let start=0;
    for (const [value, color] of parts) {
      paint(start,value,color);
      start+=value;
    }
  };
  let rates=false;
  const tile = (i, model) => {
    const box=create("article",outputs[i],undefined,"tile");
    create("h3",box,model);
    return box;
  };
  const draw = (line,i) => {
    const [n,last,prev,swapped,right,flips,wrong,repeat,moved,status,neither]=line;
    const format = value => rates ? (value*100/n).toFixed(1)+"%" : value+" / "+n;
    const cases = v => rates ? format(v)+" of cases" : v+" of "+n+" cases";
    const cell = (box,title,value,color) => {
      const row=create("div",box,undefined,"measure");
      const label=create("span",row);
      if (color) create("span",label,undefined,"mark "+color).setAttribute("aria-hidden","true");
      label.append(title);
      create("b",row,format(value));
    };
    const reader=models[i];
    const first=tile(0,reader);
    cell(first,"Last user turn",last);
    bar(first,n,[[last,"green"]]);
    cell(first,"Previous user turn",prev);
    bar(first,n,[[prev,"red"]]);
    create("p",first,format(swapped)+" correct on the previous turn with the exchanged codes.");
    const second=tile(1,reader);
    bar(second,n,[[right,"green"],[flips,"slate"],[wrong,"red"]]);
    cell(second,"Correct twice",right,"green");
    cell(second,"Answer changed",flips,"slate");
    cell(second,"Same wrong answer",wrong,"red");
    create("p",second,"On an identical repeat, the answer changed in "+cases(repeat)+".");
    const third=tile(2,reader);
    const total=moved+status+neither;
    bar(third,n,[[moved,"green"],[status,"slate"],[neither,"red"]]);
    cell(third,"Different messages",moved,"green");
    cell(third,"Citation added or lost",status,"slate");
    cell(third,"Neither cites a message",neither,"red");
    create("p",third,"The governing answer changed in "+cases(total)+". The pale area represents unchanged answers.");
  };
  function update() {
    const k=project.value;
    const panel=dataset[k];
    outputs.forEach(el=>el.replaceChildren());
    panel.forEach(draw);
    byId("rates").setAttribute("aria-pressed",String(rates));
    byId("counts").setAttribute("aria-pressed",String(!rates));
    const n=panel[0][0];
    const projectName=project.selectedOptions[0].textContent;
    byId("result").textContent=projectName+"  ·  "+n+" proposals per reader  ·  "+
      (rates?"Percent of proposals":"Count / proposals");
    const [q,l]=panel;
    byId("conclusion").textContent="With the original codes, Qwen found the previous message on "+q[2]+
      " proposals and Llama on "+l[2]+". Requiring the right message under both code assignments leaves "+
      q[4]+" and "+l[4]+" respectively, out of the same "+n+".";
    byId("explore").hidden=false;
  }
  function restore() {
    const got=/^#(all|pi|mono|excel)-(counts|rates)$/.exec(location.hash);
    project.value=got?got[1]:"all";
    rates=Boolean(got && got[2]==="rates");
    update();
  }
  function save() {
    const hash="#"+project.value+"-"+(rates?"rates":"counts");
    if (location.hash!==hash) {
      try { history.replaceState(null,"",hash); }
      catch { location.hash=hash; }
    }
    update();
  }
  project.addEventListener("change",save);
  byId("counts").addEventListener("click",()=>{ rates=false; save(); });
  byId("rates").addEventListener("click",()=>{ rates=true; save(); });
  window.addEventListener("hashchange",restore);
  restore();
})();
