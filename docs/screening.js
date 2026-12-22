(() => {
  "use strict";
  const get=id=>document.getElementById(id);
  const source=window.screenPairs;
  const sample=get("sample"), forms=get("forms");
  const nfmt=n=>n.toLocaleString("en-US");
  const cell=(el,tag,value,css)=>{
    const b=document.createElement(tag);
    if (value!==undefined) b.textContent=value;
    if (css) b.className=css;
    el.append(b);
    return b;
  };
  const row=(table,values,index)=>{
    const el=cell(table,"tr");
    for(const [j,label] of values.entries()){
      const item=cell(el,j&&index?"td":"th",label);
      if(!index) item.scope="col";
      else if(!j) item.scope="row";
      if(index && (j===index) && table.classList.contains("matrix")) item.className="agree";
    }
  };
  const pct=(d,n)=>((100*d/n).toFixed(2)+"%");
  const pp=x=>(x>0?"+":"")+x.toFixed(x!==0 && Math.abs(x)<0.005?5:2).replace("-","−");
  function panel(id,data,k,n){
    const parent=get(id);
    parent.replaceChildren();
    const t=cell(parent,"table",undefined,"matrix");
    cell(t,"caption","Votes by Qwen 7B (rows) and Mistral 7B (columns)");
    row(t,["Qwen ↓","Positive","Other"],0);
    const total=n*k;
    row(t,["Positive",pct(data[0],total),pct(data[1],total)],1);
    row(t,["Other",pct(data[2],total),pct(data[3],total)],2);
    cell(parent,"p","Agreement "+pct(data[0]+data[3],total)+" · "+nfmt(k)+" pairs per follow-up","total");
  }
  function draw(){
    const code=sample.value+"-"+forms.value;
    const {n,g,f,ci,shared:a,independent:b}=source[code];
    const title=sample.selectedOptions[0].textContent;
    const den=n*f*f;
    const add=a[0]*f-b[0], delta=2*add*100/den;
    get("population").textContent=title+"   /   "+n+" follow-ups   /   "+g+" linked groups   /   "+f+" forms";
    const reason=sample.value==="pi"?"Descriptive comparison.":
      (forms.value==="grid"?100*add>=den: add>0)?"Met the rule for this panel.":"Missed the rule for this panel.";
    const note=ci.length?"98.75% interval from "+pp(ci[0])+" to "+pp(ci[1])+" points.":"Interval unavailable below ten groups.";
    const result=get("contrast");
    result.replaceChildren();
    cell(result,"b",pp(delta)+" percentage points");
    cell(result,"span","Agreement on shared minus independent forms. "+reason+" "+note);
    panel("shared",a,f,n);
    panel("independent",b,f*f,n);
    get("margins").textContent="Qwen votes positive in "+pct(a[0]+a[1],n*f)+
        " of pairs. Mistral does so in "+pct(a[0]+a[2],n*f)+". These percentages are identical in the two tables.";
    get("twice").textContent="The change in the share of two positives is "+pp(delta/2)+
        " points. The change in the share of two other votes must be exactly the same. Each off-diagonal share changes by the opposite amount. Double the first change before rounding to recover the agreement gap.";
    const slot=get("exact");
    slot.replaceChildren();
    const t=cell(slot,"table");
    cell(t,"caption","Number of paired readings on the same "+n+" follow-ups");
    row(t,["Positive vote","Shared","Independent"],0);
    ["Both","Qwen only","Mistral only","Neither","Total","Majority"].forEach((k,j)=>{
      const u=j<4?a[j]:j===4?n*f:a[4];
      const v=j<4?b[j]:j===4?den:b[4];
      row(t,[k,nfmt(u),nfmt(v)],j+1);
    });
    get("majority").textContent="Of "+n+" follow-ups the mean number nominated is "+
      (a[4]/f).toFixed(2)+" with shared forms and "+(b[4]/(f*f)).toFixed(2)+
      " with independent forms. Difference "+pp((a[4]*f-b[4])/(f*f))+" nominations.";
    get("experiment").hidden=false;
  }
  function restore(){
    const key=location.hash.slice(1);
    const [p,d]=(Object.hasOwn(source,key)?key:"mono-grid").split("-");
    sample.value=p;
    forms.value=d;
    draw();
  }
  function change(){
    const h="#"+sample.value+"-"+forms.value;
    if(location.hash!==h){
      try {history.replaceState(null,"",h);}
      catch {location.hash=h;}
    }
    draw();
  }
  [sample,forms].forEach(el=>el.addEventListener("change",change));
  window.addEventListener("hashchange",restore);
  restore();
})();
