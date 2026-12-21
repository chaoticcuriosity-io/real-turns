(() => {
  "use strict";
  const $=id=>document.getElementById(id);
  const {orders,projects}=window.MATCHING;
  const orderOf=a=>a.map((v,i)=>i).sort((i,j)=>a[i]-a[j] || i-j);
  const pilot=orderOf(projects.pilot.readers.average.mse);
  const byId=new Map(pilot.map((v,i)=>[v,i+1]));
  const tags={single:"One call",random_four:"Four distinct calls",balanced:"Four balanced calls"};
  const letters=["ABCD","BCDA","CDAB","DABC"];
  const words={A:"Fits",B:"Conflict",C:"Unsure",D:"Outside"};
  const meanings={A:"Consistent",B:"Explicit conflict",C:"Insufficient evidence",D:"Out of scope"};
  const root=x=>100*Math.sqrt(x);
  const score=x=>root(x).toFixed(2);
  const item=(tag,name="",text="")=>{
    const x=document.createElement(tag);
    x.className=name;
    x.textContent=text;
    return x;
  };
  const svg=(tag,attrs)=>{
    const x=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for (const [k,v] of Object.entries(attrs)) x.setAttribute(k,String(v));
    return x;
  };
  if (Object.hasOwn(projects,"seven")) {
    const small=item("option","","Seven releases · small test");
    small.value="seven";
    $("sample").append(small);
  }
  let current,best,ceiling;
  const y=loss=>239-238*root(loss)/ceiling;
  const x=j=>1+574*(j-1)/575;
  const label=(name,txt)=>$(name).textContent=txt;
  function details(j) {
    const id=pilot[j-1],val=current.mse[id];
    const lower=current.mse.filter(v=>v<val).length;
    const tied=current.mse.filter(v=>v===val).length;
    $("pilotRank").value=String(j);
    $("pilotRank").setAttribute("aria-valuetext","Joint pilot rank "+j+", schedule "+id);
    for (const [k,z] of [["which",id],["rank",lower+1],["loss",score(val)]]) label(k,z);
    $("point").setAttribute("cx",x(j));
    $("point").setAttribute("cy",y(val));
    for (const key of ["x1","x2"]) $("cross").setAttribute(key,x(j));
    const status=lower===0?"No schedule has lower error here.":(lower===1?"One schedule has":lower+" of 576 schedules have")+" lower error here.";
    label("rankNote","Schedule "+id+" ranked "+j+" on the joint pilot measure. "+status+
          (tied>1?" "+tied+" schedules tie at this value.":""));
    $("meanLoss").textContent=score(current.moments.balanced[1])+" points.";
    $("calls").replaceChildren();
    orders[id].forEach((row,i)=>{
      const strip=item("div","call");
      strip.append(item("span","",String(i+1)));
      Array.from(row).forEach(m=>{
        const a=letters[i]["ABCD".indexOf(m)];
        const cell=item("div","token"+(m==="B"?" flag":""));
        cell.title=a+" = "+meanings[m];
        cell.append(item("b","",a),item("span","",words[m]));
        strip.append(cell);
      });
      $("calls").append(strip);
    });
    for (const [k,v] of [["reset",154],["first",0],["local",best]]) $(k).setAttribute("aria-pressed",String(v===id));
    $("stateLink").href="#"+[$("sample").value,$("reader").value,id].join("-");
  }
  function draw(j) {
    const study=projects[$("sample").value];
    current=study.readers[$("reader").value];
    best=orderOf(current.mse)[0];
    label("scopeLabel",$("sample").selectedOptions[0].textContent+" · "+$("reader").selectedOptions[0].textContent);
    const small=$("sample").value==="seven";
    label("frameNote",study.n+" proposals · "+study.groups+" linked groups"+(small?" · Descriptive only":""));
    $("barGrid").replaceChildren();
    const limit=Math.ceil(root(Math.max(...Object.values(current.moments).flat()))/5)*5;
    for (const [key,header] of Object.entries(tags)) {
      const row=item("div","chartrow"),span=item("span","",header),meters=item("div","meters");
      row.append(span,meters);
      current.moments[key].forEach((v,i)=>{
        const unit=item("div","trackrow");
        const bar=svg("svg",{viewBox:"0 0 480 13",preserveAspectRatio:"none","aria-hidden":"true"});
        bar.append(svg("rect",{x:0,y:0,width:480,height:13,class:"rail"}),
                   svg("rect",{x:0,y:0,width:480*root(v)/limit,height:13,class:"value"}));
        unit.append(item("span","hiddenLabel",i?"Matched":"Independent"),bar,item("b","",score(v)));
        meters.append(unit);
      });
      $("barGrid").append(row);
    }
    const [a,b]=current.moments.balanced,percent=100*(a-b)/a;
    label("gain",Math.abs(percent).toFixed(1)+"%");
    label("takeaway",(percent>=0?"less":"more")+" mean squared error when matching the balanced schedules. Root mean squared error goes from "+score(a)+" to "+score(b)+" points. Each comparison uses eight calls.");
    ceiling=5*Math.ceil(root(Math.max(...current.mse))/5);
    label("axisTop",ceiling);label("axisMiddle",ceiling/2);
    $("benchmark").setAttribute("d","M0 "+y(b)+"H576");
    const dots=document.createDocumentFragment();
    pilot.forEach((id,i)=>dots.append(svg("circle",{cx:x(i+1),cy:y(current.mse[id]),r:2.25})));
    $("dots").replaceChildren(dots);
    const spread="Of the 58 schedules with the lowest joint pilot error, "+current.overlap+" are also among the 58 lowest here.";
    const auto=$("sample").value==="pilot";
    label("spread",spread+" "+(auto?"These observations were used to choose schedule 154.":"The rank correlation with the same reader weighting on the pilot is "+current.rho.toFixed(2)+".")+(small?" This transfer is below the minimum number of proposals and groups.":""));
    label("scatterDesc","The horizontal axis is the joint pilot rank from 1 to 576. The vertical axis ranges from zero to "+ceiling+" error points. "+spread);
    details(j);
  }
  function visit() {
    const parts=location.hash.slice(1).split("-");
    const valid=parts.length===3 && Object.hasOwn(projects,parts[0]) &&
      ["average","q1","phi"].includes(parts[1]) && /^[0-9]{1,3}$/.test(parts[2]) && +parts[2]<576;
    if (!valid && $("live").hidden===false) return;
    const [name,reader,num]=valid?parts:["excel","phi","154"];
    $("sample").value=name;
    $("reader").value=reader;
    $("live").hidden=false;
    draw(byId.get(+num));
  }
  $("pilotRank").addEventListener("input",e=>details(+e.target.value));
  for (const id of ["sample","reader"]) $(id).addEventListener("change",()=>draw(+$("pilotRank").value));
  $("reset").addEventListener("click",()=>details(1));
  $("first").addEventListener("click",()=>details(byId.get(0)));
  $("local").addEventListener("click",()=>details(byId.get(best)));
  $("plotArea").addEventListener("click",e=>{
    const area=$("scatter").getBoundingClientRect();
    if (!area.width) return;
    const cx=e.clientX-area.left,cy=e.clientY-area.top;
    let nearest=1,dist=Infinity;
    pilot.forEach((id,i)=>{
      const z=(area.width*x(i+1)/576-cx)**2+(area.height*y(current.mse[id])/240-cy)**2;
      if(z<dist){nearest=i+1;dist=z;}
    });
    details(nearest);
  });
  window.addEventListener("hashchange",visit);
  visit();
})();
