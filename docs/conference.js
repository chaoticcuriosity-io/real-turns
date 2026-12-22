"use strict";
(() => {
  const video = document.getElementById("movie");
  const chapters = document.getElementById("chapters");
  const links = Array.from(chapters.querySelectorAll(".jump"));
  const follow = document.getElementById("follow");
  const notice = document.getElementById("notice");
  const count = document.getElementById("count");
  const local = location.protocol === "file:";
  const seconds = label => label.split(":").reduce((a,b) => a*60+Number(b),0);
  function attachCaptions() {
    if (!local) {
      video.append(document.getElementById("tracks").content.cloneNode(true));
      return;
    }
    // file:// pages generally cannot fetch adjacent VTT files. This is
    // the identical VTT text stored in an inert template for offline use.
    if (!window.VTTCue || !video.addTextTrack) return;
    const track = video.addTextTrack("captions","English","en");
    track.mode="hidden";
    const chunks = document.getElementById("offline").content.textContent.trim().split(/\n\n/);
    for (const chunk of chunks.slice(1)) {
      const [times,...lines] = chunk.split("\n");
      const [a,b] = times.split(" line:")[0].split(" --> ").map(seconds);
      const cue=new VTTCue(a,b,lines.join("\n"));
      cue.snapToLines=false;
      cue.line=1.5;
      track.addCue(cue);
    }
    track.mode="disabled";
  }
  let current=-1, lastHumanScroll=-Infinity;
  function mark(id,clicked=false) {
    if (id===current || !links[id]) return;
    if (links[current]) links[current].removeAttribute("aria-current");
    current=id;
    const link = links[id];
    link.setAttribute("aria-current","true");
    count.textContent = (id+1)+" / "+links.length;
    follow.href = "#text-"+link.dataset.id;
    if (clicked || (!chapters.matches(":focus-within") && performance.now()-lastHumanScroll>7500)) {
      const box=chapters.getBoundingClientRect();
      const row=link.getBoundingClientRect();
      if (row.bottom>box.bottom-4 || row.top<box.top+3)
        chapters.scrollTop+=row.top-box.top-Math.min(box.height*.24,85);
    }
  }
  function sync() {
    let id=0;
    while (id+1<links.length && +links[id+1].dataset.time<=video.currentTime+.0002) id++;
    mark(id);
  }
  function start(link) {
    clearButton();
    const id=links.findIndex(a=>a.dataset.id===link.dataset.id);
    if(id<0) return;
    mark(id,true);
    const box=video.getBoundingClientRect();
    if(box.top<-2 || box.bottom>innerHeight+2)
      video.scrollIntoView({block:"center",behavior:"instant"});
    video.currentTime=Number(link.dataset.time);
    const play=video.play();
    if (play && play.catch) {
      play.catch(err=>{if(err.name!=="AbortError") notice.hidden=false;});
    }
  }
  for (const link of document.querySelectorAll(".jump")) {
    link.addEventListener("click",event=>{
      if (event.ctrlKey || event.shiftKey || event.metaKey || event.altKey || event.button!==0) return;
      event.preventDefault();
      start(link);
    });
  }
  for (const event of ["touchstart","wheel","keydown","pointerdown"])
    chapters.addEventListener(event,()=>{lastHumanScroll=performance.now();},{passive:true});
  video.addEventListener("timeupdate",sync);
  video.addEventListener("seeked",sync);
  video.addEventListener("playing",()=>{notice.hidden=true;});
  video.addEventListener("error",()=>{notice.hidden=false;});
  const playButton=document.getElementById("start");
  function clearButton() { playButton.hidden=true; video.controls=true; }
  playButton.hidden=false;
  video.controls=false;
  video.addEventListener("click",()=>{if (!video.controls) playButton.click();});
  playButton.addEventListener("click",()=>{
    clearButton();
    video.focus({preventScroll:true});
    const play=video.play();
    if (play && play.catch) play.catch(()=>{notice.hidden=false;clearButton();});
  });
  video.addEventListener("play",clearButton);
  video.addEventListener("seeking",clearButton);
  video.addEventListener("error",clearButton);
  sync();
  attachCaptions();
  const chapter=new URLSearchParams(location.search).get("chapter");
  const entry=links.find(link=>link.dataset.id===chapter);
  if (entry) {
    // WebKit may reset a seek started inside the initial metadata event.
    // Leave that event first. A manual chapter selection always takes priority.
    const target=Number(entry.dataset.time)+.48;
    let pending=true;
    const locate=()=>{
      if (!pending || video.readyState<1) return;
      pending=false;
      clearButton();
      video.currentTime=target;
      mark(links.indexOf(entry),true);
    };
    const ready=()=>window.setTimeout(locate,260);
    for(const a of document.querySelectorAll(".jump"))
      a.addEventListener("click",()=>{pending=false;},{capture:true});
    video.addEventListener("play",locate,{once:true});
    if(video.readyState>=1) ready();
    else video.addEventListener("loadedmetadata",ready,{once:true});
  }
})();

/* A lookup on four recorded panels. No proposals, predictions or user input leave the page. */
(() => {
  const by = id => document.getElementById(id);
  const stage = by("try");
  const project = by("pick-project"), model = by("pick-model");
  const table = JSON.parse(by("observations").content.textContent);
  const list = by("arrange");
  const items = Array.from(list.children);
  const nodes = new Map(items.map(row=>[row.dataset.letter,row]));
  const moves = new Map();
  const group = () => project.value+"-"+model.value;
  const order = () => Array.from(list.children,r=>r.dataset.letter).join("");
  const say = n => n+" alarm"+(n===1?"":"s");
  function refresh() {
    const panel = table[group()];
    const key = order();
    let match = null;
    panel.film.forEach(([letters,n],i)=>{
      const button = by("pick-"+i);
      button.children[1].textContent = letters.split("").join(" ");
      button.children[2].textContent = n+" of "+panel.n+" flagged";
      button.setAttribute("aria-label", ["First","Second"][i]+" order, "+letters.split("").join(" ")+", "+say(n)+" out of "+panel.n);
      button.setAttribute("aria-pressed",String(letters===key));
      if(letters===key) match=n;
    });
    for(const row of items) {
      row.children[2].setAttribute("aria-disabled",String(!row.previousElementSibling));
      row.children[3].setAttribute("aria-disabled",String(!row.nextElementSibling));
    }
    const result = panel.other[key];
    by("run-order").textContent = key.split("").join(" ");
    by("run-count").textContent = "Alarms out of "+panel.n;
    for(const view of ["full","bm1"]) {
      by("count-"+view).textContent = String(result[view]);
      by("bar-"+view).setAttribute("width",String(400*result[view]/panel.n));
    }
    by("run-note").textContent = match===null ?
      "This order was outside the pair selected for the film. Both bars come from the separate run." :
      "With this order and full history, the film reports "+say(match)+". The separate run recorded "+say(result.full)+".";
    by("inspect-more").href = "explorer.html#"+group()+"-early-ABCD-"+key;
  }
  function change(mutate) {
    const rects = items.map(row=>row.getBoundingClientRect().top);
    for(const a of moves.values()) a.cancel();
    moves.clear();
    mutate();
    refresh();
    if(!list.animate || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    items.forEach((row,i)=>{
      const y=rects[i]-row.getBoundingClientRect().top;
      if(Math.abs(y)>1) moves.set(row,row.animate(
        [{transform:"translateY("+y+"px)"},{transform:"translateY(0)"}],
        {duration:220,easing:"cubic-bezier(.2,.7,.3,1)"}
      ));
    });
  }
  function pick(i) {
    const [letters]=table[group()].film[i];
    change(()=>list.replaceChildren(...letters.split("").map(k=>nodes.get(k))));
  }
  for(const item of items) {
    for(const b of item.querySelectorAll("button")) {
      b.addEventListener("click",()=>{
        if(b.getAttribute("aria-disabled")==="true") return;
        // Move the neighbor so that the activated control keeps keyboard focus.
        change(()=>{
          if(b.dataset.step==="-1") item.after(item.previousElementSibling);
          else item.before(item.nextElementSibling);
        });
      });
    }
  }
  for(const i of [0,1]) by("pick-"+i).addEventListener("click",()=>pick(i));
  for(const select of [model,project]) select.addEventListener("change",()=>pick(0));
  pick(0);
  stage.hidden=false;
  for(const a of document.querySelectorAll(".try-link")) {
    a.hidden=false;
    a.addEventListener("click",e=>{
      if(!(e.altKey||e.metaKey||e.ctrlKey||e.shiftKey)) by("movie").pause();
    });
  }
  if(location.hash==="#try") stage.scrollIntoView({block:"start"});
})();
