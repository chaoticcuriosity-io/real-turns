"use strict";
(() => {
  const keys = ["family","reader","frame","outcome"];
  const filters = document.getElementById("filters");
  const fields = keys.map(id => document.getElementById(id));
  const rows = [...document.querySelectorAll("tr[data-reader]")];
  const groups = [...document.querySelectorAll(".group[data-family]")];
  const count = document.getElementById("total");
  function update(save) {
    const settings = new URLSearchParams();
    for (const field of fields) if (field.value) settings.set(field.id,field.value);
    let n = 0;
    for (const r of rows) {
      const family = r.closest(".group").dataset.family;
      r.hidden = !fields.every(el => !el.value || el.value === (el.id === "family" ? family : r.dataset[el.id]));
      if (!r.hidden) ++n;
    }
    for (const section of groups) section.hidden = !section.querySelector("tbody tr:not([hidden])");
    count.textContent = n ? n+" of "+rows.length+" measures" : "No measures match these filters. Reset to see all studies.";
    if (save) {
      const hash = settings.toString();
      try { history.replaceState(null,"",location.pathname+location.search+"#"+(hash || "scores")); } catch (_) { /* local file */ }
    }
  }
  function initial() {
    const raw = location.hash.slice(1);
    if (raw && !raw.includes("=")) return;
    const params = new URLSearchParams(raw);
    for (const el of fields) {
      const value = params.get(el.id);
      el.value = [...el.options].some(opt => opt.value === value) ? value : "";
    }
    update(false);
    if (raw && filters.scrollIntoView) filters.scrollIntoView({block:"start"});
  }
  for (const field of fields) field.addEventListener("change",()=>update(true));
  document.getElementById("clear").addEventListener("click",()=>{
    for (const field of fields) field.value = "";
    update(true);
  });
  filters.hidden = false;
  window.addEventListener("hashchange",initial);
  initial();
})();
