"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const query = byId("query");
  const status = byId("status");
  const cards = [...document.querySelectorAll("#events article")].map(node => {
    const files = [...node.querySelectorAll("li")];
    const detail = files.map(row => row.textContent + " " + row.dataset.sha).join(" ");
    const label = node.querySelector(".heading").textContent + " " + (node.querySelector(".reason")?.textContent || "");
    const code = node.id.slice(6).toLowerCase();
    return {node, code, label:label.toLowerCase(), detail:detail.toLowerCase(), flags: node.dataset.status.split(" ")};
  });
  function update() {
    const q = query.value.trim().toLowerCase();
    const exact = cards.some(card => card.code === q);
    let count=0;
    for (const card of cards) {
      const show = (!status.value || card.flags.includes(status.value)) &&
        (exact ? card.code===q : card.label.includes(q) || card.detail.includes(q));
      card.node.hidden=!show;
      if (show) count++;
    }
    byId("matches").textContent=count===0 ? "No matching questions. Clear or change the filters." :
      count===1 ? "1 question" : count+" questions";
  }
  function clearFilters(){
    query.value="";
    status.value="";
    update();
  }
  function jump() {
    const hit=cards.find(c=>"#"+c.node.id===location.hash);
    if(!hit) return;
    if(hit.node.hidden) clearFilters();
    hit.node.querySelector("details").open=true;
    if(typeof hit.node.scrollIntoView==="function") hit.node.scrollIntoView({block:"start"});
  }
  byId("clear").addEventListener("click",()=>{clearFilters();query.focus();});
  query.addEventListener("input",update);
  status.addEventListener("change",update);
  window.addEventListener("hashchange",jump);
  byId("filters").hidden=false;
  update();
  jump();
})();
