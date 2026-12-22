// Protocol 54A. Loaded into the checked local audit template before initial rendering.
const ordinaryRender=render;
function omitted(i,map=reviews){
  return packet.overlaps[i].some(j=>map.get(records[j].id)?.step==="private");
}
function needs(i,map=reviews){
  return packet.requires[i].filter(j=>!omitted(j,map)&&map.get(records[j].id)?.step!=="done");
}
function eligibleNow(i){return !omitted(i)&&!needs(i).length;}
function orderedRatings(map){
  const finished=new Set();
  for(const [key,rating] of map.entries()){
    const i=index.get(key);
    if(packet.requires[i].some(j=>!finished.has(j)))return false;
    if(rating.step==="done")finished.add(i);
  }
  return true;
}
function showCounts(){
  const kept=records.filter((r,i)=>!omitted(i)&&reviews.get(r.id)?.step==="done").length;
  const hidden=records.filter((r,i)=>omitted(i)).length;
  $("progress").textContent=kept+" complete · "+hidden+" excluded for privacy · "+records.length+" total";
}
render=function(i){
  if(!Number.isInteger(i)||i<0||i>=records.length)return;
  if(eligibleNow(i)){
    ordinaryRender(i);
  }else{
    pos=i;
    $("jump").value=String(i);
    $("history").replaceChildren();
    $("inspect").hidden=true;
    $("stage").hidden=true;
    $("proposal").textContent="";
    $("previous").disabled=i===0;
    $("next").disabled=i===records.length-1;
    for(const id of ["change","scope","related","verdict","reason"]){
      $(id).value="";$(id).disabled=true;
    }
    $("reveal").hidden=true;
    $("finish").disabled=true;
    $("privacy").disabled=true;
    $("export").disabled=reviews.size===0;
    $("load").disabled=reviews.size>0;
    message(omitted(i)?"Hidden because of a privacy exclusion in overlapping evidence.":
      "Later evidence is hidden. Finish item "+(needs(i)[0]+1)+" first, or choose Next unfinished.");
  }
  showCounts();
};
nextOpen=function(){
  for(let j=1;j<=records.length;j++){
    const k=(pos+j)%records.length;
    if(eligibleNow(k)&&!done(reviews.get(records[k].id))){render(k);return;}
  }
  render(pos);message("No remaining eligible items. Export the private decisions before closing.");
};
$("todo").onclick=nextOpen;
for(const id of ["finish","reveal","privacy"]){
  const ordinary=$(id).onclick;
  $(id).onclick=()=>{if(eligibleNow(pos)&&!$(id).disabled)ordinary();};
}
const restore=$("load").onchange;
$("load").onchange=async()=>{
  try{
    const f=$("load").files[0];
    if(!f||f.size>2000000||reviews.size)throw new Error();
    const raw=JSON.parse(await f.text());
    if(!Array.isArray(raw.reviews)||!raw.reviews.length)throw new Error();
    const map=new Map();
    for(const a of raw.reviews){
      if(!index.has(a.id)||map.has(a.id)||!valid(records[index.get(a.id)],a))throw new Error();
      map.set(a.id,a);
    }
    if(!orderedRatings(map)||$("load").files[0]!==f)throw new Error();
    await restore();
    if(reviews.size){
      const k=records.findIndex((r,i)=>eligibleNow(i)&&!done(reviews.get(r.id)));
      if(k>=0)render(k);
      message("Private decisions restored. Keep this file local.");
    }
  }catch{
    $("load").value="";
    message("Could not import the review. Use the original chronological export.");
  }
};
const extraGuide=document.createElement("p");
extraGuide.textContent="Related histories are ordered so a later turn cannot be read before its earlier proposal has been assessed. Excluding a record for privacy also hides records sharing that message. Their exclusions do not create new judgments.";
$("guide").append(extraGuide);
document.querySelector(".tip").textContent="Exclude this item and overlapping messages for privacy. No additional ratings will be recorded. Export your decisions before closing.";
