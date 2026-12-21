(() => {
  "use strict";
  const grid = window.THRESHOLDS;
  if (!grid) return;
  const el = id => document.getElementById(id);
  const selector = el("cutchoice"), input = el("cutrange");
  const x = i => 45 + 5.16 * i;
  function update(event) {
    const {n,orders,counts} = grid[selector.value];
    const i = Number(input.value), cut = (i/100).toFixed(2);
    const y = z => 196 - 176*z/n;
    const point = (j,k) => x(j).toFixed(2)+" "+y(counts[j][k]).toFixed(2);
    if (!event || event.target===selector) {
      const low=counts.map((_,i)=>point(i,0)), high=counts.map((_,i)=>point(i,1));
      el("cutlow").setAttribute("d","M"+low.join(" L"));
      el("cuthigh").setAttribute("d","M"+high.join(" L"));
      el("cutarea").setAttribute("d","M"+low.concat(high.reverse()).join(" L")+" Z");
      el("cutmax").textContent=n;
    }
    const [a,b]=counts[i];
    el("cutline").setAttribute("x1",x(i));
    el("cutline").setAttribute("x2",x(i));
    el("cutpoint").setAttribute("cx",x(i));
    el("cutpoint").setAttribute("cy",y(a));
    el("cutsquare").setAttribute("x",x(i)-6);
    el("cutsquare").setAttribute("y",y(b)-6);
    el("cutvalue").textContent=cut;
    input.setAttribute("aria-valuetext",cut);
    const cells=[["● Low · "+orders[0],a+"/"+n],["■ High · "+orders[1],b+"/"+n],
                 ["Added alarms",String(b-a)]];
    el("cutstats").replaceChildren(...cells.map(([label,value])=>{
      const outer=document.createElement("span"), num=document.createElement("strong");
      num.textContent=value;
      outer.append(label,num);
      return outer;
    }));
    document.querySelectorAll("[data-cut]").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.cut===i)));
  }
  document.querySelectorAll("[data-cut]").forEach(b=>b.addEventListener("click",()=>{
    input.value=b.dataset.cut;
    update();
  }));
  input.addEventListener("input",update);
  selector.addEventListener("change",update);
  update();
  el("cutcontrols").hidden=false;
})();
