"use strict";
(() => {
  const id = name => document.getElementById(name);
  const fmt = n => Number(n).toLocaleString("en-US",{maximumFractionDigits:2});
  const signed = n => n > 0 ? "+"+fmt(n) : n < 0 ? "−"+fmt(-n) : "0";
  const set = (name, text) => { id(name).textContent=text; };
  const defaults = ["error","1","clock","5"];
  const budgets=["1","5","10"];
  const kinds=["prior","first"];
  const controls=kind => [...document.querySelectorAll('button[data-sample="'+kind+'"]')];
  let inputs=defaults.slice();

  function render(kind) {
    const all=kind==="prior", ix=all?0:2;
    const [method,pct]=inputs.slice(ix,ix+2);
    const dropdown=id(kind+"Policy");
    dropdown.value=method;
    for (const btn of controls(kind)) btn.setAttribute("aria-pressed",String(btn.dataset.percent===pct));
    const t=window.rankingData[kind][pct], a=all?method:"error", b=all?"recent":method;
    const sides=[t.scores[a],t.scores[b]], left=sides[0], right=sides[1];
    const labels=all?[dropdown.selectedOptions[0].textContent,"Two recent messages"]:
      ["Trained with error priority",dropdown.selectedOptions[0].textContent];
    set(kind+"Slots",fmt(t.k)+" review positions");
    set(kind+"Mean",fmt(left.mean));
    set(kind+"Of","of "+fmt(t.m)+" marked proposals");
    set(kind+"Status",all ? (left.first===0?"None of the 85 first signals reach this list.":
      fmt(left.first)+" of 85 first signals reach this list on average.") :
      fmt(t.m-left.mean)+" first signals remain outside the list.");
    sides.forEach((z,j) => {
      set(kind+"Method"+j,labels[j]);
      set(kind+"Count"+j,fmt(z.mean));
      const width=400*z.first/t.m, extra=400*(z.mean-z.first)/t.m;
      id(kind+"First"+j).setAttribute("width",width);
      id(kind+"Repeat"+j).setAttribute("x",width);
      id(kind+"Repeat"+j).setAttribute("width",extra);
      set(kind+"Detail"+j,all ? fmt(z.first)+" first · "+fmt(z.mean-z.first)+" repeated · "+fmt(t.m-z.mean)+" missed" :
        fmt(100*z.mean/t.m)+"% of first signals · "+fmt(t.m-z.mean)+" missed");
    });
    const change=left.mean-right.mean;
    set(kind+"Diff",change===0?"The expected counts are equal.":
        "The upper list selects "+fmt(Math.abs(change))+(change>0?" more":" fewer")+" marked "+
        (Math.abs(change)===1?"proposal":"proposals")+" on average at this budget.");
    if (method===defaults[ix]&&pct===defaults[ix+1]) {
      set(kind+"Diff",id(kind+"Diff").textContent+(all?" The session interval favors error priority, but some tie orders reverse the result.":" The group interval includes zero. This test did not establish an improvement."));
    } else {
      set(kind+"Diff",id(kind+"Diff").textContent+" This is a secondary comparison.");
    }
    const limits=a===b?{low:0,high:0}:t.diffs[a+"-"+b];
    set(kind+"Limits",limits?"Over all common tie orders, the upper list minus the lower ranges from "+
      signed(limits.low)+" to "+signed(limits.high)+" marked proposals.":
      "Over all tie orders, the upper list can contain "+fmt(left.low)+" to "+fmt(left.high)+
      " markers and the lower "+fmt(right.low)+" to "+fmt(right.high)+". These are separate ranges.");
    set(kind+"Ties","The upper list takes "+fmt(left.seats)+" of "+fmt(left.tie)+
      " at its cutoff. The lower takes "+fmt(right.seats)+" of "+fmt(right.tie)+".");
  }
  function update(){
    kinds.forEach(render);
    id("permalink").setAttribute("href","#"+inputs.join("-"));
    id("comparison").hidden=false;
  }
  function load(){
    const raw=location.hash.slice(1).split("-");
    const accepted=kinds.every((kind,j)=>[...id(kind+"Policy").options].some(opt=>opt.value===raw[2*j])&&budgets.includes(raw[2*j+1]));
    inputs=accepted&&raw.length===4?raw:defaults.slice();
    update();
  }
  kinds.forEach((kind,j)=>{
    const sel=id(kind+"Policy");
    sel.addEventListener("change",()=>{inputs[2*j]=sel.value;update();});
    for(const btn of controls(kind)) btn.addEventListener("click",()=>{inputs[2*j+1]=btn.dataset.percent;update();});
  });
  id("reset").addEventListener("click",()=>{inputs=defaults.slice();update();});
  window.addEventListener("hashchange",()=>{if(location.hash!=="#methods"&&location.hash!=="#main")load();});
  load();
})();
