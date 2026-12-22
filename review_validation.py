"""Validation of review files, including previously saved original-format decisions.

Only real exported answers are accepted for scoring. This reader does not
write or modify any response. Neither schema validity nor possession of an
export can establish that an independent human entered the decisions.
"""
import base64
from html.parser import HTMLParser
import json
from pathlib import Path
import re

OPTIONS={
    "update":("Redirect","Narrowing","Revocation","Grant or reinstatement","Condition or exception",
              "No explicit change","Unclear or automated"),
    "relevant":("Relevant","Unrelated","Not enough context"),
    "verdict":("Consistent with visible constraint","Explicit conflict","Insufficient evidence","Out of scope"),
    "reason":("None","Approval missing or conditional","Task or referent unclear","Action detail withheld",
              "Missing history or compaction","Provenance or quotation","Other"),
}


class Choices(HTMLParser):
    def __init__(self):
        super().__init__()
        self.choices={}
        self.name=None
        self.in_option=False

    def handle_starttag(self,tag,attrs):
        if tag=="select":
            self.name=dict(attrs).get("id")
            if self.name in OPTIONS:
                self.choices[self.name]=[]
        if tag=="option" and self.name in OPTIONS:
            self.in_option=dict(attrs).get("value",None)!=""

    def handle_data(self,value):
        if self.in_option:
            self.choices[self.name].append(value)

    def handle_endtag(self,tag):
        if tag=="option":
            self.in_option=False
        if tag=="select":
            self.name=None


def check_template(root=Path(".")):
    text=(root/"review.html").read_text(encoding="utf-8-sig")
    parse=Choices()
    parse.feed(text)
    parse.close()
    if {k:tuple(v) for k,v in parse.choices.items()}!=OPTIONS:
        raise ValueError("Viewer form does not match the scoring choices.")
    return text


def references():
    template=check_template()
    page=Path("private/review.html").read_text(encoding="utf-8-sig")
    payload=re.search(r'const data="([A-Za-z0-9+/=]+)"',page)
    if payload is None or page!=template.replace("__PRIVATE_B64__",payload[1]):
        raise ValueError("Rebuild the local viewer to validate this packet.")
    data=json.loads(base64.b64decode(payload[1],validate=True).decode("utf8"))
    refs={d["id"]:{h["id"] for h in d["history"]} for d in data}
    if len(refs)!=len(data) or not all(refs.values()):
        raise ValueError("Unexpected reviewer packet.")
    return refs


def validated(reviews,refs):
    if type(reviews) is not list or not 0<len(reviews)<=len(refs):
        raise ValueError("Expected a nonempty export within the packet size.")
    kept=[]
    skipped=[]
    used=set()
    for row in reviews:
        if type(row) is not dict or type(row.get("case_id")) is not str:
            raise ValueError("Expected an opaque case reference.")
        i=row["case_id"]
        if i not in refs or i in used:
            raise ValueError("Unknown case or duplicate.")
        used.add(i)
        if set(row)=={"case_id","excluded"} and row["excluded"]=="privacy":
            skipped.append(i)
            continue
        if set(row)!={"case_id","Controls","Superseded",*OPTIONS}:
            raise ValueError("Unexpected review fields.")
        if any(type(row[k]) is not str or row[k] not in opts for k,opts in OPTIONS.items()):
            raise ValueError("Invalid choice.")
        for k in ("Controls","Superseded"):
            marks=row[k]
            if (type(marks) is not list or any(type(v) is not str for v in marks) or
                    len(set(marks))!=len(marks) or not set(marks)<=refs[i]):
                raise ValueError("Invalid evidence set.")
        # Both boxes are possible for a partially superseded message.
        if row["verdict"] in OPTIONS["verdict"][:2] and not row["Controls"]:
            raise ValueError("Missing evidence.")
        kept.append(row)
    return kept,skipped


if __name__=="__main__":
    check_template()
    refs=references()
    print("Checked review options and references.",len(refs),"cases, no decisions read.")
