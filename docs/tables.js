/* Filter static public documentation. No network, user data or persistent state. */
(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const norm=text=>text.trim().toLowerCase().replace(/[_./-]+/g," ").replace(/\s+/g," ");
  const groups=[...document.querySelectorAll("main article")].map(card=>{
    const heading=norm(card.querySelector(".record").textContent+" "+card.dataset.study);
    const files=[...card.querySelectorAll(".file")].map(row=>({
      row,
      filename:row.querySelector(".name a").textContent.toLowerCase(),
      program:row.querySelector(".program").textContent.toLowerCase(),
      encoded:row.textContent.toLowerCase(),
      text:heading+" "+norm([row.querySelector(".name a").textContent,
        row.querySelector(".program").textContent,
        ...[...row.querySelectorAll("code")].map(c=>c.textContent)].join(" "))
    }));
    return {card,files};
  });
  const sections=[...document.querySelectorAll("main section")];
  const total=groups.reduce((n,g)=>n+g.files.length,0);
  function apply() {
    const area=$("area").value;
    const words=$("term").value.trim().toLowerCase().split(/\s+/g).filter(Boolean);
    function match(file,word) {
      if(word.endsWith(".csv")) return file.filename===word.split("/").at(-1);
      if(word.endsWith(".py")) return file.program===word.split("/").at(-1);
      if(word.includes("_")) return file.encoded.includes(word);
      return file.text.includes(norm(word));
    }
    let count=0;
    for (const {card,files} of groups) {
      const inArea=!area||card.dataset.section===area;
      let matches=0;
      for (const file of files) {
        const show=inArea&&words.every(word=>match(file,word));
        file.row.hidden=!show;
        if (show) matches++;
      }
      count+=matches;
      card.hidden=matches===0;
    }
    for (const section of sections) section.hidden=!section.querySelector("article:not([hidden])");
    $("found").textContent=count+" of "+total+" tables";
    $("none").hidden=count!==0;
  }
  function reset() {
    $("term").value="";
    $("area").value="";
    apply();
  }
  $("term").addEventListener("input",apply);
  $("area").addEventListener("change",apply);
  $("reset").addEventListener("click",()=>{reset();$("term").focus()});
  window.addEventListener("hashchange",()=>{
    const key=location.hash.slice(1);
    if (!/^(table-[a-z0-9_]+|study-([0-9]+[A-Z]?|All))$/.test(key)) return;
    const element=$(key);
    if (element && element.closest("[hidden]")) {
      reset();
      element.scrollIntoView();
    }
  });
  $("filter").hidden=false;
  apply();
})();
