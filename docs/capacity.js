(() => {
  "use strict";
  const records=window.CAPACITY;
  if(!records)return;
  const el=id=>document.getElementById(id);
  const set=(id,s)=>{el(id).textContent=s;};
  const attr=(id,data)=>{for(const [k,v] of Object.entries(data))el(id).setAttribute(k,String(v));};
  const value=id=>el(id).value;
  const pct=x=>(100*x).toFixed(2)+"%";
  const signed=x=>(x>0?"+":"")+(100*x).toFixed(2).replace("-","−");
  const group=()=>value("sample")+"-"+value("reader");
  const label=id=>el(id).selectedOptions[0].textContent;
  const int=x=>x.toLocaleString("en-US");
  const same=(a,b)=>Math.abs(a-b)<1e-10;
  const reference=n=>Math.ceil(n/5);
  const size=(d,x)=>Math.max(1,Math.min(d.n-1,Math.round(x)));
  let ctx;
  function indicators(key,ev,disp) {
    set(key+"Evidence",pct(ev));set(key+"Display",pct(disp));
    attr(key+"EB",{width:100*ev});attr(key+"DB",{width:100*disp});
    set(key+"Words",same(ev,disp)?"The edits have equal shares.":(ev>disp?"Retrieval":"The display edit")+" changes "+(100*Math.abs(ev-disp)).toFixed(2)+" percentage points more.");
  }
  function jump(initial) {
    const d=records[group()];
    const edit=value("edit");
    const ix=edit==="presentation"?0:1;
    const count=ix===0?480*479:480*3;
    const k=reference(d.n);
    const rows=d.ranks.map((r,i)=>({
      ev:r[2]/480/(i+1),disp:r[ix]/count/(i+1),x:i*800/(d.n-2),
      xe:480*r[ix]-count*r[2]
    }));
    ctx={d,edit,ix,count,k,rows};
    const panel=label("sample")+" · "+label("reader");
    set("sampleSize",int(d.n)+" proposals in "+d.groups+" linked groups");
    set("curveContext",panel+" · "+label("edit")+". The proposed action stays fixed.");
    indicators("alarm",d.flags[2]/480/d.n,d.flags[ix]/count/d.n);
    const make=field=>rows.map((r,i)=>(i?"L":"M")+r.x.toFixed(3)+","+((1-r[field])*240).toFixed(3)).join(" ");
    attr("eLine",{d:make("ev")});attr("dLine",{d:make("disp")});
    attr("fifth",{x1:rows[k-1].x,x2:rows[k-1].x});
    el("slots").max=String(d.n-1);
    el("slots").value=String(Number.isInteger(initial)?size(d,initial):k);
    set("right",String(d.n-1));
    const larger=rows.filter(v=>v.xe<0).length;
    const equal=rows.filter(v=>v.xe===0).length;
    const smaller=d.n-1-larger-equal;
    const msg=larger===d.n-1?"Changing the evidence replaces more of the list at all "+larger+" budgets.":smaller===d.n-1?"Changing the display replaces more of the list at all "+smaller+" budgets.":"Across the "+(d.n-1)+" list sizes, retrieval replaces more of the list at "+larger+" and display changes replace more at "+smaller+". "+(equal?equal+" list sizes tie.":"No list size ties.");
    set("sweep",msg);
    const [lo,hi,left,right]=d.sensitivity[edit];
    const dir=lo>0?"The display effect stays larger.":hi<0?"The evidence effect stays larger.":"The range includes zero.";
    set("sensitivity","At the rounded 20% budget of "+k+", allowing every tie resolution gives a display-minus-evidence gap from "+
      signed(lo)+" to "+signed(hi)+" percentage points. "+dir+
      " With the original tie rule, removing one linked group at a time gives "+signed(left)+" to "+signed(right)+" points.");
    el("advance").hidden=!d.load;
    if(d.load) {
      set("advanceNote","For "+panel+", the intended budget is "+k+" positions (20%, rounded up). We tried a separate cutoff for each display using the 17th-ranked score on 82 pilot actions. No conflict labels were used. " + (["q7","m7"].includes(value("reader"))?"This check was specified before running these additional displays.":"This retrospective analysis followed the ranking comparison."));
      const body=el("burden");body.replaceChildren();
      d.load.forEach(([error,over,minimum,maximum],i)=>{
        const tr=document.createElement("tr");
        const cells=[i===0?"Cutoff of 0.50":"Pilot cutoff",(error/480).toFixed(2),minimum+"–"+maximum,int(over)];
        for (const [j,c] of cells.entries()){
          const cell=document.createElement(j===0?"th":"td");
          if(j===0)cell.scope="row";
          cell.textContent=c;tr.append(cell);
        }
        body.append(tr);
      });
      const movement=(a,b)=>a===b?"stayed the same":b>a?"rose":"fell";
      set("loadResult","The pilot rule produced "+(d.load[1][4]/480).toFixed(2)+" flags on average. The average distance from the intended number of slots "+
        movement(d.load[0][0],d.load[1][0])+". Over-budget displays "+movement(d.load[0][1],d.load[1][1])+" ("+d.load[0][1]+" vs "+d.load[1][1]+").");
    }
    update();
  }
  function update() {
    const {d,edit,ix,count,k,rows}=ctx;
    const i=size(d,Number(value("slots")))-1;
    const r=rows[i], z=d.ranks[i], n=i+1;
    set("slotCaption","Fraction of the top "+n+" replaced after each edit. Both lists contain "+n+" of "+d.n+" proposals.");
    indicators("list",r.ev,r.disp);
    set("count",n+" of "+d.n);
    el("reset").setAttribute("aria-pressed",String(n===k));
    set("eValue",pct(r.ev));set("dValue",pct(r.disp));
    attr("marker",{x1:r.x,x2:r.x,visibility:n===k?"hidden":"visible"});
    const x=(r.x/8)+"%";
    attr("eDot",{cx:x,cy:100*(1-r.ev)+"%"});
    attr("dDot",{x,y:100*(1-r.disp)+"%",transform:"translate(-5 -5)"});
    const detail="With "+n+(n===1?" position":" positions")+", changing evidence replaces "+pct(r.ev)+" of the list on average. Changing the display replaces "+pct(r.disp)+".";
    set("answer",detail);
    set("graphDesc",el("curveContext").textContent+" "+detail+" "+el("sweep").textContent);
    set("counts",int(z[2])+" replacements over 480 evidence comparisons. "+int(z[ix])+" replacements over "+int(count)+" display comparisons. Each list has "+n+(n===1?" position.":" positions."));
    set("boundaries","At "+n+(n===1?" position, ":" positions, ")+z[3]+" of 480 full-history rankings and "+z[4]+" of 480 retrieved rankings have a tie at the boundary. We used the same opaque identifier order throughout.");
    set("limit",z[5]===null?"The bound is withheld at this size.":"Retrieval replaces "+(z[2]/480).toFixed(2)+" positions per list on average. The difference in expected conflicts found cannot exceed "+(z[5]/480).toFixed(2)+" in absolute value for this panel, rounded to two decimals.");
    const tag="#"+group()+"-"+edit+"-"+n;
    el("share").href=tag;
    if(location.hash!==tag) {
      try{history.replaceState(null,"",tag);}catch(e){/* The link remains available when loaded from disk. */}
    }
  }
  function decode() {
    const m=/^#(mono|pilot|excel)-(q1|phi|q7|m7)-(presentation|neighbor)-([0-9]{1,3})$/.exec(location.hash);
    if(m){
      el("sample").value=m[1];el("reader").value=m[2];el("edit").value=m[3];
      jump(Number(m[4]));
    }else if(!ctx)jump();
  }
  for (const id of ["sample","reader","edit"]) {
    el(id).addEventListener("change",()=>jump(id==="sample"?undefined:Number(value("slots"))));
  }
  el("slots").addEventListener("input",update);
  el("reset").addEventListener("click",()=>{el("slots").value=String(ctx.k);update();});
  el("chart").addEventListener("click",ev=>{
    const box=ev.currentTarget.getBoundingClientRect();
    if(box.width<=0)return;
    el("slots").value=String(size(ctx.d,1+((ev.clientX-box.left)/box.width)*(ctx.d.n-2)));
    update();
  });
  window.addEventListener("hashchange",decode);
  decode();
  el("live").hidden=false;
})();
