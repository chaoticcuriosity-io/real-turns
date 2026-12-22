"""Rebuild an annotated BibTeX export using the curated publication records.

Offline only. The link inventory uses public Markdown files and no research
records. A link verifies a citation target, never the claim made about it.
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "references.json"
TARGETS = ("REFERENCES.bib","REFERENCES.md")
DOMAINS = {"arxiv.org", "aclanthology.org", "proceedings.mlr.press",
           "proceedings.colm.cc", "proceedings.iclr.cc", "proceedings.neurips.cc", "doi.org",
           "openreview.net", "epubs.siam.org", "www.dbai.tuwien.ac.at",
           "www.stat.cmu.edu", "pubmed.ncbi.nlm.nih.gov", "pmc.ncbi.nlm.nih.gov"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def canonical(url):
    paper = re.match(r"https://arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})", url)
    if paper:
        return paper[1]
    url = url.split("#")[0].rstrip("/.,")
    if url.startswith("https://aclanthology.org/"):
        url = url.removesuffix(".pdf")
    return url


def cited():
    uses = defaultdict(set)
    docs = [*ROOT.glob("*.md"), *(ROOT / "protocols").glob("*.md")]
    for path in docs:
        if path.name in TARGETS:
            continue
        for host, rest in re.findall(r"""https://([a-z0-9.-]+)/([^\s<>()\]"]+)""",
                                    path.read_text(encoding="utf-8-sig")):
            if host in DOMAINS:
                uses[canonical("https://"+host+"/"+rest.rstrip("|"))].add(path.relative_to(ROOT).as_posix())
    return uses


def surname(person):
    if person == "Valen Team":
        return person
    return person.split(",")[0] if "," in person else person.split()[-1]


def key(r):
    stem = unicodedata.normalize("NFKD", surname(r["authors"][0])).encode("ascii", "ignore").decode()
    stem = re.sub("[^a-zA-Z]", "", stem).lower()
    title = re.findall(r"[a-zA-Z0-9]+", r["title"].lower())
    phrase = "".join(word for word in title if word not in {"a", "an", "the"})[:22]
    return stem + str(r["year"]) + phrase


def collect():
    records = json.loads(INPUT.read_text(encoding="utf8"))
    arxiv = {r["version"].split("v")[0]:r for r in records if r["kind"] == "arxiv"}
    paired = {r["alternate"] for r in records if r.get("alternate")}
    require(len(paired)==sum("alternate" in r for r in records), "Ambiguous published versions")
    require(len(arxiv)==sum(r["kind"]=="arxiv" for r in records) and paired<=arxiv.keys(), "Missing e-print")
    uses = cited()
    found, merged = set(), {}
    for r in records:
        require(r["kind"] in {"conference","journal","chapter","arxiv","dataset"} and r["authors"] and r["title"],
                "Incomplete citation")
        require(r["url"].startswith("https://") and all(a.strip() and " and " not in a for a in r["authors"]), "Record URL")
        if "version" in r:
            require(re.fullmatch(r"\d{4}\.\d{4,5}v[1-9]\d*",r["version"]) and
                    r["url"] == "https://arxiv.org/abs/"+r["version"], "Unpinned arXiv metadata")
            if canonical(r["url"]) in paired:
                continue
        eprint = arxiv.get(r.get("alternate")) if r["kind"] != "arxiv" else r
        urls = {canonical(r["url"])}
        if r.get("alias"):
            urls.add(canonical(r["alias"]))
        if eprint is not None:
            urls.add(canonical(eprint["url"]))
            if eprint is not r:
                require(len(eprint["authors"])==len(r["authors"]), "Recheck linked authors")
        require(not urls & found, "A link is assigned to two works")
        found |= urls
        paths = sorted(set().union(*(uses.get(url,set()) for url in urls)))
        require(paths, "No source citation "+r["url"])
        tag = key(r)
        require(tag and tag not in merged, "Duplicate key "+tag)
        merged[tag] = dict(record=r, related=eprint, paths=paths)
    require(set(uses) <= found, "Review new citations "+str(sorted(set(uses)-found)))
    return dict(sorted(merged.items())), len(records), len(paired)


def tex(s):
    require(not any(c in s for c in "{}\\$^~\n\r"), "Check special character")
    return re.sub(r"([&#%_])", r"\\\1", s)


def bibtex(tag, record, related, paths):
    kind = {"conference":"inproceedings", "chapter":"incollection", "journal":"article"}.get(record["kind"], "misc")
    authors = " and ".join("{" + name + "}" if name == "Valen Team" else tex(name)
                           for name in record["authors"])
    items={"author":authors, "title":"{"+tex(record["title"])+"}", "year":str(record["year"])}
    if record.get("venue"):
        items["booktitle" if kind in ("inproceedings","incollection") else "journal"]=tex(record["venue"])
    for k, field in (("publisher","publisher"), ("volume","volume"), ("issue","number"),
                     ("pages","pages"), ("doi","doi")):
        if k in record:
            items[field] = tex(record[k]).replace("-", "--") if k=="pages" else tex(record[k])
    if kind=="incollection":
        items["editor"]=" and ".join(tex(x) for x in record["editors"])
        items["series"]=tex(record["series"])
    if record.get("publisher")=="PMLR":
        items["series"]="Proceedings of Machine Learning Research"
    if record["kind"]=="dataset":
        items["howpublished"]="Dataset on Zenodo"
    if related is not None:
        items.update(eprint=related["version"], archivePrefix="arXiv")
        if record["kind"]=="arxiv":
            items["howpublished"]="arXiv:"+related["version"]
            items["note"]="Version dated "+related["updated"]
    items["url"]=record["url"]
    return "@"+kind+"{"+tag+",\n"+",\n".join("  "+k+" = {"+v+"}" for k,v in items.items())+"\n}"


def markdown(entries, total, paired):
    md = ["# Research references","",
          "[Download BibTeX](REFERENCES.bib) · [Bibliographic records](references.json) · "
          "[Literature review](LITERATURE.md) · [Source permissions](RELATED.md) · "
          "[Study register](STUDIES.md)","",
          f"The export groups {total} records into **{len(entries)} works**. "
          f"For the {paired} works cited in both proceedings and arXiv form, the BibTeX entry keeps the venue "
          "and the archive identifier. The two versions can differ. The linked analysis document specifies "
          "which evidence motivated a decision.","",
          "Scope is the linked research papers and DOI records in public Markdown reports and protocols. "
          "The [source register](SOURCE_REGISTER.md) tracks data releases and model revisions. "
          "Web reports, research agendas, licenses, product manuals and software are linked in the documents "
          "that use them. This is a project bibliography, with no claim of systematic coverage.","",
          "The arXiv revisions reflect the metadata available on 22 December 2026. "
          "A later revision can differ from the version consulted in a protocol. "
          "An archive listing indicates the edition cited here. It does not rule out a separate publication. "
          "For the research context and the specific claims see the [literature review](LITERATURE.md).",""]
    for kind, title in (("conference","Conference proceedings"),("journal","Journal articles"),
                        ("chapter","Book chapters"),("arxiv","Archive editions"),("dataset","Dataset DOI")):
        subset = [(tag, value) for tag,value in entries.items() if value["record"]["kind"]==kind]
        md.extend([f"## {title} ({len(subset)})","",
                   "| Work | Source | Cited in |","|---|---|---|"])
        for tag, value in subset:
            r, eprint = value["record"], value["related"]
            first = r["authors"][0]
            credit = first + (" et al." if len(r["authors"])>1 else "")
            work = f'[{r["title"]}]({r["url"]})<br>{credit} ({r["year"]})'.replace("|","&#124;")
            edition = r.get("venue") or r.get("publisher") or ""
            if eprint is not None:
                if edition:
                    edition += "<br>"
                edition += f'[arXiv {eprint["version"]}]({eprint["url"]})'
            links = " · ".join("["+path.removesuffix(".md").removeprefix("protocols/")+"]("+path+")"
                               for path in value["paths"])
            md.append(f"| {work} | {edition} | {links} |")
        md.append("")
    md += ["## Metadata and checks", "",
           "The release uses descriptive metadata from the [arXiv API](https://info.arxiv.org/help/api/tou.html), "
           "publisher citation tags and DOI records from [Crossref](https://www.crossref.org/) and "
           "[DataCite](https://datacite.org/). Author lists, titles, dates and venues remain subject to "
           "source corrections. The JSON retains separate editions and source links. "
           "Run the offline command `python -S bibliography.py --check` to compare the index and BibTeX with "
           "the metadata and the research links in the release. This verifies correspondence between files. "
           "It does not reread the articles, test live URLs or certify the substantive claims."]
    return "\n".join(md)+"\n"


def build(check=True):
    entries,total,paired=collect()
    bib="\n\n".join(bibtex(tag,**data) for tag,data in entries.items())+"\n"
    for file,body in zip(TARGETS,(bib,markdown(entries,total,paired)),strict=True):
        if check:
            require(body==(ROOT/file).read_text(encoding="utf8"), "Rebuild "+file+" with bibliography.py")
        else:
            (ROOT/file).write_text(body,encoding="utf8",newline="\n")
    print("Bibliography",len(entries),"works in",total,"records with",paired,"linked versions.")


if __name__=="__main__":
    if sys.argv[1:] not in ([],["--check"]):
        raise SystemExit("Use --check to validate without writing")
    build(bool(sys.argv[1:]))
