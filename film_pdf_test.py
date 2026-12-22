"""Read the finished illustrated transcript with an independent PDF parser."""
import json
import re
from urllib.parse import urlsplit

from pypdf import PdfReader

from film_text import DATA,ROOT,ON_SCREEN,SITE,references,short

PDF=ROOT/"docs"/"conference.pdf"

def norm(t):return " ".join(t.split())

def require(ok,where):
    if not ok:raise ValueError(where)

def check(doc,pdf=PDF):
    p=PdfReader(pdf,strict=True)
    expected=len(doc["scenes"])+4
    require(len(p.pages)==expected==len(p.outline),"Unexpected companion length")
    require(not p.is_encrypted and not p.attachments,"No extra payload or encryption")
    meta=p.trailer["/Root"]["/Metadata"].get_object().get_data().decode("utf8")
    for label in ("SIL OPEN FONT LICENSE","DM Sans","Source Serif 4","IBM Corp"):
        require(label in meta,"Missing typeface credit")
    links=0
    for i,page in enumerate(p.pages):
        require(p.get_destination_page_number(p.outline[i])==i,"PDF outline target")
        visible=norm(page.extract_text())
        require("ILLUSTRATED TRANSCRIPT" in visible,"Page footer")
        require(590<float(page.mediabox.width)<596 and 841<float(page.mediabox.height)<843,"Page size")
        targets=set()
        destinations=[]
        for ref in page.get("/Annots",[]):
            a=ref.get_object()
            require(a["/Subtype"]=="/Link","Unexpected companion annotation")
            left,bottom,right,top=map(float,a["/Rect"])
            require(12<left<right<583 and 16<bottom<top<824,"Clipped link")
            if "/A" in a:
                action=a["/A"]
                url=action["/URI"]
                require(action["/S"]=="/URI" and urlsplit(url).scheme=="https","Link type")
                targets.add(url)
            else:
                dest=a["/Dest"]
                require(dest[1]=="/Fit","Local link")
                destinations.append(p.get_page_number(dest[0].get_object()))
            links+=1
        require(SITE in targets and 1 in destinations,"Contents and home links")
        if i==1:require(set(destinations)==set(range(1,expected)),"Contents page")
        if not 3<=i<expected-1:continue
        seg=doc["scenes"][i-3]
        require(short(seg["global_start"]) in visible and norm(seg["title"]) in visible,"Chapter header")
        require(all(norm(b["text"]) in visible for b in seg["beats"]),"Spoken text "+seg["id"])
        require(norm(ON_SCREEN[seg["id"]]) in visible,"Illustration text "+seg["id"])
        require({u for _,u in references(seg)}|{SITE+"conference.html?chapter="+seg["id"]}<=targets,"Source links")
        images=[v.get_object() for v in page["/Resources"]["/XObject"].values() if v.get_object()["/Subtype"]=="/Image"]
        require(len(images)==1 and images[0]["/Width"]*9==images[0]["/Height"]*16,"Film still")
    print(len(p.pages),"illustrated pages,",links,"links. Transcribed narration and visual notes agree.")

if __name__=="__main__":
    check(json.loads(DATA.read_bytes()))
