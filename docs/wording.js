// Use only published aggregates. Null denotes a withheld value, never zero.
(() => {
  "use strict";
  const rows = window.wordingResults;
  const get = id => document.getElementById(id);
  const filters = ["project","reader","view"].map(get);
  const modes = {enum:"Four allowed values",free:"Unrestricted"};
  const requests = {original:"One word",explicit:"Explicit JSON"};
  const selected = () => filters.map(x=>x.value).join("-");
  const initial = selected();
  function el(type, text, css) {
    const node = document.createElement(type);
    if (text!==undefined) node.textContent=text;
    if (css) node.className=css;
    return node;
  }
  function pct(x, n) {
    return (x<0?"−":x>0?"+":"")+(Math.abs(x)*100/n).toFixed(1);
  }
  function range([,lo,hi], n) {
    if (lo===null || hi===null) return "withheld";
    return (lo===hi?pct(lo,n):pct(lo,n)+" to "+pct(hi,n))+" percentage points";
  }
  function draw() {
    const key=selected();
    const data=rows[key], n=data.n;
    get("permalink").href="#"+key;
    get("sample").textContent=filters.map(x=>x.selectedOptions[0].textContent).join(" · ")+" · "+n+" proposals";
    const root=get("rows"), panel=get("breakdown");
    root.replaceChildren();
    panel.replaceChildren();
    for (const [mode,title] of Object.entries(modes)) {
      const record=data[mode], card=el("div",undefined,"response");
      card.append(el("h3",title));
      const table=el("table");
      table.append(el("caption",title+" · first attempt out of "+n));
      const columns=table.createTHead().insertRow();
      for (const text of ["Request","Evidence","Insufficient","Invalid"]) {
        const cell=el("th",text);
        cell.scope="col";
        columns.append(cell);
      }
      const body=table.createTBody();
      for (const [request,label] of Object.entries(requests)) {
        const [valid,changes,possible,full,invalid,one,missing]=record[request];
        const strip=el("div",undefined,"strip "+request);
        const track=el("div",undefined,"track"), bar=el("span");
        track.setAttribute("aria-hidden","true");
        if (changes===null) track.classList.add("hidden-data");
        else {
          bar.style.width=changes*100/n+"%";
          track.append(bar);
        }
        strip.append(el("span",label),track,el("b",changes===null?"—":changes+" / "+n));
        const info=el("p",valid+" complete sets of four"+(possible===null?"":possible===changes?"":" · up to "+possible+" changes possible"),"coverage");
        card.append(strip,info);
        for (const [name,c,excluded] of [["Full",full,invalid],["One",one,missing]]) {
          const tr=body.insertRow(), th=el("th",label);
          th.scope="row";
          tr.append(th);
          for (const value of [name,c,excluded]) tr.insertCell().textContent=value??"—";
        }
      }
      card.append(el("p","Wording effect · "+range(record.limits,n),"difference"));
      root.append(card);
      panel.append(table);
    }
    const bounds=data.interaction.limits;
    get("interaction").textContent="Interaction · "+range(bounds,n)+"  ("+bounds[0]+" of "+n+" complete comparisons)";
    get("display").hidden=false;
  }
  function restore() {
    const hash=location.hash.slice(1);
    if(hash==="main") return;
    const values=(Object.hasOwn(rows,hash)?hash:initial).split("-");
    filters.forEach((item,i)=>{item.value=values[i];});
    draw();
  }
  filters.forEach(input=>input.addEventListener("change",()=>{
    try {history.replaceState(null,"","#"+selected());} catch {location.hash=selected();}
    draw();
  }));
  window.addEventListener("hashchange",restore);
  if(location.hash==="#main") draw();
  else restore();
})();
