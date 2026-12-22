(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const pages = Array.from(document.querySelectorAll("main article"));
  const total = pages.length;
  let notes=false, all=false, showing=0;
  const fromHash = () => Math.max(0,pages.findIndex(x=>location.hash==="#"+x.id));
  function draw(index,scroll=true) {
    showing = Math.min(total-1,Math.max(index,0));
    const active = pages[showing];
    document.body.classList.toggle("single",!all);
    pages.forEach((page,i)=>{
      page.hidden = !all && i!==showing;
      page.querySelector("aside").hidden = !notes;
    });
    $("notes").setAttribute("aria-pressed",String(notes));
    $("all").setAttribute("aria-pressed",String(all));
    $("jump").value=active.id;
    $("back").disabled=showing===0;
    $("forward").disabled=showing===total-1;
    $("status").textContent="Slide "+(showing+1)+" of "+total+". "+active.querySelector("h1,h2").textContent;
    if(scroll) {
      if(all)active.scrollIntoView({block:"start"});
      else window.scrollTo(0,0);
    }
  }
  function change(index){
    draw(index);
    const hash="#"+pages[showing].id;
    if(location.hash!==hash) {
      try { history.replaceState(null,"",hash); }
      catch { location.hash=hash; }
    }
  }
  function toggle(){
    notes=!notes;
    draw(showing,false);
    if(notes&&!all) {
      const a=pages[showing].querySelector("aside");
      if(a.getBoundingClientRect().top>innerHeight-100) a.scrollIntoView({block:"nearest"});
    }
  }
  function full(){
    if(!document.fullscreenEnabled)return;
    if(document.fullscreenElement)document.exitFullscreen().catch(()=>{});
    else {
      all=false;notes=false;draw(showing);
      document.documentElement.requestFullscreen().catch(()=>{
        $("status").textContent="Full screen is unavailable in this window.";
      });
    }
  }
  pages.forEach((page,i)=>page.querySelector(".see").addEventListener("click",e=>{
    if(e.ctrlKey||e.shiftKey||e.altKey||e.metaKey)return;
    e.preventDefault();
    if(!notes) { notes=true; draw(i,false); }
    page.querySelector("aside").scrollIntoView({block:"nearest"});
  }));
  $("screen").hidden=!document.fullscreenEnabled;
  $("back").addEventListener("click",()=>change(showing-1));
  $("forward").addEventListener("click",()=>change(showing+1));
  $("jump").addEventListener("change",()=>change($("jump").selectedIndex));
  $("notes").addEventListener("click",toggle);
  $("print").addEventListener("click",()=>window.print());
  $("all").addEventListener("click",()=>{all=!all;draw(showing);});
  $("screen").addEventListener("click",full);
  document.addEventListener("fullscreenchange",()=>{
    document.body.classList.toggle("present",Boolean(document.fullscreenElement));
    draw(showing);
  });
  window.addEventListener("hashchange",()=>draw(fromHash()));
  let touch=null;
  document.addEventListener("touchstart",e=>{
    touch=e.touches.length===1&&!e.target.closest("a,button,select") ? e.touches[0] : null;
  },{passive:true});
  document.addEventListener("touchend",e=>{
    const from=touch;
    touch=null;
    if(!from||all||e.touches.length!==0)return;
    const to=e.changedTouches[0],dx=to.clientX-from.clientX,dy=to.clientY-from.clientY;
    if(Math.abs(dx)>=65&&Math.abs(dx)>2*Math.abs(dy))change(showing+(dx<0?1:-1));
  },{passive:true});
  document.addEventListener("touchcancel",()=>{touch=null;},{passive:true});
  document.addEventListener("keydown",e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||e.target.closest("select,input,textarea"))return;
    if(e.target.closest(".scroll") && ["ArrowLeft","ArrowRight"].includes(e.key))return;
    if(e.key===" " && e.target.closest("a,button"))return;
    switch(e.key.toLowerCase()){
      case "n":toggle();break;
      case "f":full();break;
      case "arrowleft":case "pageup":change(showing-1);break;
      case "arrowright":case "pagedown":change(showing+1);break;
      case " ":if(all)return;change(showing+(e.shiftKey?-1:1));break;
      case "home":change(0);break;
      case "end":change(total-1);break;
      default:return;
    }
    e.preventDefault();
  });
  document.querySelector("nav").hidden=false;
  draw(fromHash());
})();
