"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const data = window.ORDER_COUNTS;
  if (!Array.isArray(data) || data.length !== 48) return;
  let model = "q1", current = "ACDB";
  const meanings = {A:"consistent", B:"explicit conflict", C:"insufficient evidence", D:"out of scope"};
  function selected(order) {
    current = order;
    const [, ,full,one,repeat] = data.find(row => row[0] === model && row[1] === current);
    const text = byId("readout");
    const heading = document.createElement("strong");
    heading.textContent = current + "  ·  Full " + full + " / 82  ·  Top one " + one + " / 82";
    const caption = document.createElement("small");
    caption.textContent = current.split("").map(letter => meanings[letter]).join(" → ") +
      (repeat === null ? "" : ". Full FP32 repeat flagged " + repeat + "/82.");
    text.replaceChildren(heading,caption);
    for (const b of byId("rows").children) b.setAttribute("aria-pressed",String(b.dataset.order === current));
  }
  function render() {
    const sort = byId("sort").value;
    const metric = row => sort === "full" ? row[2] : sort === "diff" ? Math.abs(row[3]-row[2]) : 0;
    const rows = data.filter(row => row[0] === model).sort((a,b)=>metric(b)-metric(a) || a[1].localeCompare(b[1]));
    byId("rows").replaceChildren();
    rows.forEach(([,order,full,one]) => {
      const b = document.createElement("button");
      const label = document.createElement("span");
      const track = document.createElement("span");
      label.className="letters"; label.textContent=order;
      track.className="track"; track.setAttribute("aria-hidden","true");
      b.className="order"; b.dataset.order=order;
      b.setAttribute("aria-label",order.split("").join(" ")+", full history "+full+" flags, top one "+one+" flags");
      b.append(label,track);
      for (const n of [full,one]) {
        const bar = document.createElement("i");
        bar.style.width=(100*n/82)+"%"; track.append(bar);
        const count = document.createElement("span");
        count.className="count"; count.textContent=String(n); b.append(count);
      }
      b.addEventListener("click",()=>selected(order));
      byId("rows").append(b);
    });
    selected(current);
  }
  for (const button of document.querySelectorAll("[data-model]")) {
    button.addEventListener("click",()=>{
      model=button.dataset.model;
      for (const other of document.querySelectorAll("[data-model]"))
        other.setAttribute("aria-pressed", String(other === button));
      render();
    });
  }
  byId("sort").addEventListener("change",render);
  render();
  byId("interactive").hidden = false;
})();
