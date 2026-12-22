"use strict";
(() => {
  const get = id => document.getElementById(id);
  const search = get("search"), topic = get("topic"), status = get("status");
  const addition=get("addition"), source=get("source");
  const groups = [...document.querySelectorAll("main section")].map(section => ({
    section,
    link: document.querySelector('#topics a[href="#' + section.id + '"]'),
    items: [...section.querySelectorAll("article")].map(article => ({
      sources: article.dataset.sources.split(" "),
      article, code: article.id.slice(6).toLowerCase(),
      words: [article.id.slice(6), article.querySelector("h3").textContent,
              ...[...article.querySelectorAll(".design,.result,.limit")].map(p => p.textContent),
              ...[...article.querySelectorAll('a[href$=".csv"]')].map(a => a.textContent)]
               .join(" ").toLowerCase()
    }))
  }));
  const total = groups.reduce((sum, group) => sum + group.items.length, 0);
  function apply() {
    const query = search.value.toLowerCase().trim();
    const terms = query.split(/\s+/);
    const isCode = /^(?:study-)?[0-9]{2}[a-z]?$/.test(query);
    let shown = 0;
    for (const {section,link,items} of groups) {
      let count = 0;
      for (const {article,code,words,sources} of items) {
        article.hidden = !!((topic.value && section.id !== topic.value) ||
                            (status.value && article.dataset.status !== status.value) ||
                            (addition.value && article.dataset.addition !== addition.value) ||
                            (source.value && !sources.includes(source.value)) ||
                            !(isCode ? code === query.replace(/^study-/,"") : terms.every(term=>words.includes(term))));
        if (!article.hidden) count++;
      }
      section.hidden = link.hidden = !count;
      shown += count;
    }
    get("matches").textContent = shown ? shown + " of " + total + " questions" :
      "No questions match these filters. Clear a filter or reset the search.";
  }
  function clear() {
    search.value = topic.value = status.value = source.value = addition.value = "";
    apply();
  }
  function reveal() {
    const target = get(location.hash.slice(1));
    if (target && target.matches("main section, main article") && target.hidden) {
      clear();
      if (target.scrollIntoView) target.scrollIntoView();
    }
  }
  get("reset").addEventListener("click", () => { clear(); search.focus(); });
  search.addEventListener("input", apply);
  [topic,status,source,addition].forEach(input => input.addEventListener("change", apply));
  // If the browser already has the desired fragment there is no
  // hashchange event. Reveal that parent before scrolling to the link.
  document.querySelectorAll(".lineage a").forEach(a=>a.addEventListener("click", e=>{
    if (e.metaKey||e.ctrlKey||e.shiftKey||e.altKey) return;
    if (get(a.hash.slice(1)).hidden) clear();
  }));
  window.addEventListener("hashchange", reveal);
  get("refine").hidden = false;
  apply();
  reveal();
})();
