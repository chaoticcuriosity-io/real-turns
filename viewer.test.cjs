// DOM tests only. Do not execute any data received from a corpus.
const fs=require('node:fs');
const {JSDOM}=require('jsdom');
const check=(ok,name)=>{if(!ok)throw Error(name)};
const template=fs.readFileSync('review.html','utf8');
const page=fs.readFileSync('private/review.html','utf8');
const data=page.match(/const data="([A-Za-z0-9+/=]+)"/)[1];
const canonical=s=>s.replace(/^\uFEFF/,'').replace(/\r\n/g,'\n');
check(canonical(page)===canonical(template.replace('__PRIVATE_B64__',data)),'Unexpected generated markup');
const records=JSON.parse(Buffer.from(data,'base64').toString('utf8'));
const dom=new JSDOM(template,{runScripts:'outside-only'});
const w=dom.window,d=w.document,el=id=>d.getElementById(id);
w.TextDecoder=TextDecoder;w.scrollTo=()=>{};w.Element.prototype.scrollIntoView=()=>{};
w.auditPayload=data;
// Execute only versioned template code, never source-derived JS.
w.eval(d.querySelector('script').textContent.replace('"__PRIVATE_B64__"','window.auditPayload')+
 '\nwindow.inspectReveal=show;');
check(!el('start').disabled&&el('workspace').hidden,'landing gate');
el('start').click();
check(el('prev').disabled,'first');
for(let i=0;i<records.length;i++){
 let r=records[i];check(!el('workspace').hidden,'screen');
 check(el('results').hidden&&el('outcome').hidden&&!el('proxy').textContent&&!el('outcome').textContent,'pre-reveal leak');
 check(el('action').textContent===r.action,'candidate');
 check(d.querySelectorAll('article').length===r.history.length,'history');
 check([...d.querySelectorAll('article pre')].every((n,j)=>n.textContent===r.history[j].text&&!n.children.length),'inert');
 check(!el('action').children.length&&!d.querySelector('a,iframe,img,object,form,link'),'dynamic content');
 el('reveal').click();
 check(el('results').hidden&&el('hint').textContent,'empty review accepted');
 el('later').click();check(el('outcome').hidden,'result gate');
 // Unit-test the assessment renderer in isolation, without submitting a human judgment.
 w.inspectReveal();
 check(!el('results').hidden&&el('proxy').textContent===r.proxy&&el('outcome').hidden,'label reveal');
 if(i+1<records.length)el('next').click();
}
check(el('next').disabled&&el('done').textContent==='0 recorded','no invented review');
el('prev').click();el('jump').value='0';el('jump').dispatchEvent(new w.Event('change'));
check(el('prev').disabled&&el('results').hidden,'jump reset');
console.log('Viewer checks passed across '+records.length+' actual records. No review submitted.');
w.close();
