"""Offline source and model crosswalk. Reads only public Python source and study metadata."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
import ast
import re

import registry

ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT/"SOURCE_REGISTER.md"

# Each study has at least one family. A family denotes lineage, not a count of cases.
FAMILIES=[
    ("Pilot and substudies", "pi", "01 01A 02 02A 40B"),
    ("Other pilot screens", "tc", "01 14 49 51 52 54B 56B"),
    ("Filtered public chat", "wc", "01 05 06B 08 15 23 35 35B 41 46 47 55 55B 59 61 64 65 67 76"),
    ("Independent source reconstruction, including the original exclusions", "pi tc mono excel", "71 74 74A 77"),
    ("Transfer projects", "mono excel", "02 03 03A 07 20 20B 50 50B 56 65"),
    ("Three Pi projects, including design or threshold fitting", "pi mono excel",
     "02B 04 06A 10 11 12 12B 14 17 18 19 22 29 31 36 37 38 39 40 40C 42 43 43B 44 45 48 48B 49 51 52 53 54B 56B 58 60 63 68 69 72 73 75 78"),
    ("Seven smaller Pi releases", "mcp auto computer nes queue hud symphony", "40B 40C 52"),
    ("Alarm transition projects", "kobold slides tui glass pinet", "52 54"),
    ("Outside coding releases", "julien openhands", "04A"),
    ("AgentLogs linkage only", "agentlogs", "09 09B 09C"),
    ("Published annotation package", "annotations", "13"),
    ("Wisp sessions", "wisp", "16 42"),
    ("PublicAI open sample", "sample", "21 21B 26 26B 26C 27 28 30 33 33B 34 34B 62 62B 66 70"),
    ("Recording structures and recovery", "tracebench echo", "24 24B 25"),
    ("Session exports", "vt codex", "32 32B 32C"),
    ("Codex tag correction", "codex", "42"),
    ("Research project permission channels", "orchestra normalized", "57"),
]
CHECKPOINTS=("q1","q7","m7","phi","ll8","q32","ll70")
# Revisions from observed adapter constants, reviewed together and held fixed.
EXPECTED={'pi': ('thomasmustier/pi-extensions-sessions', 'd72eff68eac647517921989b250bb0b9475e2968'),
 'tc': ('trace-commons/agent-traces', '112ebd4d03ce852b00e935d523107c3d0c9a65bf'),
 'wc': ('allenai/WildChat-1M', 'f12f35c1a0a6084770f68fa40a6167d36b1984e1'),
 'mono': ('thomasmustier/pi-mono-sessions', 'c69a50cb9b94463768ae94eda88d946c5d0be937'),
 'excel': ('thomasmustier/pi-for-excel-sessions', 'c56d6623ec2f558737ad804dd9f36163dbd0860d'),
 'julien': ('julien-c/pi-sessions', '700416886204bcdbca133373daed3d2504c853cf'),
 'openhands': ('OpenHands/openhands-feedback', 'facf45600d625510b98222ec584a8c9ac59272a2'),
 'tracebench': ('dayvidpham/TraceBench', '215dffba4c9e0cf91b27212fa3bc72e7714458e6'),
 'echo': ('contextecho2026/persona-drift-contextecho', '732f23b2105698f52645f3cceb3d18e44ef9fcc2'),
 'vt': ('vinhnx90/vtcode-sessions', '78049282e2b4fddb2a6d93a0a0e4784a7bd05fc1'),
 'codex': ('RangaPrasath/coding-sessions', '9745612dbb84733bd9da15544e7ca8cebaa82c2a'),
 'q7': ('Qwen/Qwen2.5-7B-Instruct', 'a09a35458c702b33eeacc393d103063234e8bc28'),
 'm7': ('mistralai/Mistral-7B-Instruct-v0.3', 'c170c708c41dac9275d15a8fff4eca08d52bab71'),
 'q1': ('Qwen/Qwen2.5-1.5B-Instruct', '989aa7980e4cf806f80c7fef2b1adb7bc71aa306'),
 'q32': ('qwen2.5:32b', '9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368'),
 'll70': ('llama3.1:70b', '711a9e8463afd8edd580debd3b5c521521ebe55ba95bb80d576f4149969e07c6'),
 'agentlogs': ('risenlab/agentlogs', '26d873c4774c19038b3bfe53acf5931bf5d5798f'),
 'annotations': ('ND-SaNDwichLAB/coding-agent-misalignment', 'c887cc920129b2db0bdf218c8550e98f74f42f7c'),
 'wisp': ('crispwisp/wisp-claude-code-sessions', 'c2c90b59174318ab0b163ec9c9ac82bb879288ce'),
 'sample': ('publicai-dev/Trajector-SWE-20K-sample', '474da07147b2ae1782a86838ce3eef11552dc7b2'),
 'phi': ('microsoft/Phi-3.5-mini-instruct', '2fe192450127e6a83f7441aef6e3ca586c338b77'),
 'll8': ('llama3.1:8b', '46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e'),
 'mcp': ('thomasmustier/codex-computer-use-mcp-sessions', 'd68cdd44ef0939f30d3e2de21caaf9783651f20f'),
 'auto': ('thomasmustier/pi-auto-compact-sessions', '01dd15a1dba7c1d5c1e932736ecbbac841f2dcc3'),
 'computer': ('thomasmustier/pi-computer-use-sessions', '8353644936ee6cf1a718aec251c250a5773fd257'),
 'nes': ('thomasmustier/pi-nes-sessions', '47d55a2545e0db79909b74f61e3a5dd06fcf8680'),
 'queue': ('thomasmustier/pi-queue-steer-sessions', 'ed8b99c81570649fa67dca0bd7ed1cad88c13006'),
 'hud': ('thomasmustier/pi-session-hud-sessions', '30c913878e1090972daa8b80d04d71bf21e33615'),
 'symphony': ('thomasmustier/pi-symphony-sessions', '0697350f9654d0cd98cc81c37aab1ab8d58d345e'),
 'kobold': ('moikapy/0xKobolds', '50d5828c62757953a90a25328ad2450f646fc987'),
 'slides': ('thomasmustier/clean-slides-sessions', '5e53f2d2805c7a64fb2a723dd81601e504629c87'),
 'tui': ('thomasmustier/economist-tui-sessions', '4677c01face70c24a104c85dd5bb2f42052e46b0'),
 'glass': ('thomasmustier/pine-of-glass-sessions', '6a335bccb1b5558ed48f11af5f3bd6c36ab4aa87'),
 'pinet': ('thomasmustier/pinet-sessions', '687928bb07eb417a048a90a4e4e9a93cd2683ec7'),
 'orchestra': ('mucahitrtn/repro-agent-traces-claude-codex', 'cecb3bb6654e925076fc01a0a375c70149eaa311'),
 'normalized': ('ayodejiades/neurips2026-repro-agent-traces', '55ccf4180d56cd8e22222d940d34edb277e62ca2'),
 'parent': ('publicai-dev/Trajector-SWE-20K', 'a27856d4f49af6326b807ddd0c6a40234b01a6a8')}


def require(test,label):
    if not test:
        raise ValueError("Source register needs review. "+label)


@lru_cache(None)
def tree(name):
    return ast.parse((ROOT/(name+".py")).read_text(encoding="utf-8-sig"),filename=name)


def literal(file,key):
    hit,=[n.value for n in tree(file).body if isinstance(n,ast.Assign)
          and any(isinstance(t,ast.Name) and t.id==key for t in n.targets)]
    return ast.literal_eval(hit)


def collect():
    rows={}
    used=defaultdict(list)

    def add(file,key,values):
        item=tuple(values[:2])
        require(key not in rows or item==rows[key],"Name or revision disagreement for "+key)
        require(re.fullmatch(r"[A-Za-z0-9][.a-zA-Z0-9_/-]*(:[0-9]+b)?",item[0]) and
                re.fullmatch("[a-f0-9]{64}" if ":" in item[0] else "[a-f0-9]{40}",item[1]),"Pin format for "+key)
        rows[key]=item
        used[key].append(file)

    for file,container in [("sources","S"),("transfer","PROJECTS"),("outside","SOURCES"),
                           ("recording_sources","RELEASES"),("transition_sources","PROJECTS"),("export_shapes","DATA"),
                           ("permission_shapes","RELEASES"),("models","MODELS"),("larger","MODELS")]:
        for k,pair in literal(file,container).items():
            add(file,k,pair)
    for key,file,field in [("agentlogs","linkage","DATA"),("annotations","observability","REPO"),
                           ("wisp","operator_frame","NAME"),("sample","trajector","REPO")]:
        add(file,key,(literal(file,field),literal(file,"REV")))
    add("phi","phi",(literal("phi","name"),literal("phi","rev")))
    for key,n,d in [("ll8","MODEL","DIGEST"),("q32","BIG","PIN")]:
        add("spark",key,(literal("spark",n),literal("spark",d)))
    for k,(name,rev,_,_) in literal("small_sources","PROJECTS").items():
        add("small_sources",k,("thomasmustier/"+name+"-sessions",rev))
    for k,pair in literal("offer_source","SOURCES").items():
        add("offer_source",{"export":"codex","wisp":"wisp"}[k],pair)
    add("trajector","parent",(rows["sample"][0].removesuffix("-sample"),literal("trajector","MAIN")))
    return rows,used


def audit():
    rows,used=collect()
    require(rows==EXPECTED,"Change in at least one frozen adapter")
    require(len({ref[0].casefold() for ref in rows.values()})==len(rows),"One repository under multiple keys")
    require(len({ref[1] for ref in rows.values()})==len(rows),"Shared revision under multiple keys")
    require({k for k,v in used.items() if len(v)>1}=={"wisp","codex","q32"},"Undeclared adapter reuse")
    require(tuple(rows[k][1] for k in literal("review_readers","READERS"))==
            literal("review_readers","REVISIONS"),"Reader replication pins disagree")
    repeat_pins=literal("restore_latest","PINS")
    require(tuple(rows[k][1] for k in literal("factorial","CHECKPOINTS"))==repeat_pins,
            "Restore latest pins changed")
    state_pins=literal("monitor_states","PIN")
    require(state_pins=={k:rows[k][1] for k in ("q1","phi")},"State recording pins changed")
    # Full Git object names in the documentation converter refer to this repository.
    # They are not Hugging Face dataset or model revisions.
    published={"bb51a19719bfbb6f446c6c926102a0ed0a55d798",
               "11b4f96664f0bdecb001054004091cbd7285cbe5"}
    owners={name for names in used.values() for name in names}
    pins={v[1]:k for k,v in rows.items()}
    for p in sorted(ROOT.glob("*.py")):
        name=p.stem
        if name=="source_register":
            continue
        for n in ast.walk(tree(name)):
            if not isinstance(n,ast.Constant) or not isinstance(n.value,str):
                continue
            s=n.value
            if s in pins:
                ok=name in used[pins[s]] or (name=="review_readers" and pins[s] in ("m7","q7"))
                ok|=name=="restore_latest" and s in repeat_pins
                ok|=name=="monitor_states" and s in state_pins.values()
                require(ok,"Unlisted constant for "+pins[s]+" in "+name)
            if re.fullmatch(r"[0-9a-f]{40}",s) or any(t in s for t in
                    ("huggingface.co/api/datasets/","raw.githubusercontent.com/")):
                # The offline converter rewrites this project's public links to local files.
                local_table=(name=="reader_bundle" and s==
                             "https://raw.githubusercontent.com/chaoticcuriosity-io/real-turns/main/")
                local_table|=(name=="croissant_export" and s==
                              "https://raw.githubusercontent.com/chaoticcuriosity-io/real-turns/")
                notice_endpoint=(name=="notice_snapshot" and s=="https://huggingface.co/api/datasets/")
                # These two constants are a production dependency. No font is
                # a model or a source of recorded interactions.
                film_typeface=(name=="film_fonts" and s in (
                    "ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9",
                    "https://raw.githubusercontent.com/google/fonts/"))
                # Local public Git objects for the project-wide computation table.
                # research_history.py verifies both against the public history.
                compute_history=(name=="research_history" and s in (
                    "3d51d9299fa435740f55ed9b5e64c854cb1d1a7a",
                    "d526aa42654d4d53b8aacf308f0c0abe8c4d11d2"))
                require(name in owners or name=="review_readers" or local_table or notice_endpoint or film_typeface or
                        compute_history or
                        (name=="restore_latest" and s in repeat_pins) or
                        (name=="monitor_states" and s in state_pins.values()) or
                        (name=="evaluation_export" and s in published),
                        "Unknown pin or adapter in "+name)
    linked=defaultdict(set)
    for _,keys,ids in FAMILIES:
        for k in keys.split():
            linked[k].update(ids.split())
    require(set(linked)==set(rows)-set(CHECKPOINTS)-{"parent"},"Incomplete source key coverage")
    registered={r[0] for _,_,group in registry.GROUPS for r in group}
    require(set.union(*linked.values())==registered,"Incomplete study coverage")
    require(linked["wisp"]=={"16","42"} and linked["codex"]=={"32","32B","32C","42"},"42C reuse")
    return rows,used,linked


def link(k,ref):
    repo,pin=ref
    if ":" in repo:
        return "`"+repo+"`"
    base="https://github.com/" if k=="annotations" else "https://huggingface.co/"+("" if k in CHECKPOINTS else "datasets/")
    return f"[{repo}]({base}{repo}/tree/{pin})"


def ref_code(files):
    return ", ".join(f"[{file}.py]({file}.py)" for file in files)


def build(check=False):
    rows,used,linked=audit()
    ids=set.union(*linked.values())
    names=Counter(rows[k][0].split("/")[0].casefold() for k in linked)
    require(names["thomasmustier"]==14,"Pi publisher count")
    summary=f"{len(ids)} registered questions draw on {len(linked)} source releases or annotation packages"
    text=[
        "# Source register",
        "",
        f"**{summary}.** Fourteen repositories share one Pi publisher. Several others produced no eligible proposals. Some analyses only inspect schema, aggregate labels or structural fields. A new study number, publication platform, repository or revision does not establish independent users, sessions, decisions or evidence of safety.",
        "",
        "Study numbers show the source family, including screens, development, comparisons with earlier decisions and pilot fitting where relevant. A family may supply no observations to a specific endpoint. Use the individual [study plans and reports](STUDIES.md) for exact denominators, and [source notes](RELATED.md) for attribution, access restrictions and exclusions. All names below identify public repositories. Individual records remain local.",
        "",
        "## Shared sources",
        "",
        "| Family | Keys | Study numbers |","|---|---|---|"]
    for title,keys,studies in FAMILIES:
        text.append(f"| {title} | {', '.join(keys.split())} | {', '.join(studies.split())} |")
    text.extend(["","## Revisions and code","",
        "The links identify the exact release. The code column lists declarations of the release pin. Later scripts often import the same declaration or work from an earlier local cache. Each release appears once here.",
        "","| Key | Publisher and repository | Revision | Declared in |","|---|---|---|---|"])
    for k in sorted(linked,key=lambda key:rows[key][0].casefold()):
        text.append(f"| {k} | {link(k,rows[k])} | `{rows[k][1]}` | {ref_code(used[k])} |")
    text.extend(["","### Provenance only","",
        f"We checked metadata for {link('parent',rows['parent'])} at `{rows['parent'][1]}`. The analysis uses the PublicAI Foundation open sample under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). This parent release adds zero observations. The register excludes metadata searches where no corpus was taken forward. We did not access gated SWE-chat transcripts. Study 13 examines aggregate categories from a separate published annotation release, including its SWE-chat partition.",
        "","## Model identifiers","",
        "These are the public checkpoint revisions for local Transformers models and SHA-256 manifest digests for the local Ollama tags. Model names alone do not identify a quantization, prompt template or runtime. See [reproduction](REPRODUCE.md) for precision and request settings. Distinct readers are measurements on repeated inputs.",
        "","| Key | Model or local tag | Revision or digest | Declared in |","|---|---|---|---|"])
    for k in CHECKPOINTS:
        text.append(f"| {k} | {link(k,rows[k])} | `{rows[k][1]}` | {ref_code(used[k])} |")
    text.extend(["","## How this register was checked","",
        "We created this crosswalk **after** a source-history error. The [correction to 42](protocols/42c-prior-use.md) concerns the repeated Wisp and Coding Sessions revisions. The [reanalysis](OFFERS.md) also reinstated the earlier Codex tag and echo rules and checked every published Pi count. The single repeated checkpoint digest in the two Ollama adapters identifies the same 32B model.",
        "",
        "Run `python -S source_register.py --check` without network access. It compares declarations in the public scripts with a frozen inventory, checks for repeated names or revisions under multiple keys and requires a source family for every study in the register. It also looks for undeclared revision literals and common dataset endpoints in other Python modules. The source-to-study mapping was manually coded by the AI assistant. Static checks cannot establish the completeness of that mapping, who contributed records, whether another publisher included overlapping sessions, or the absence of earlier access.",
        "",
        "Before describing a candidate release as new, run `python -S source_register.py --lookup OWNER/REPOSITORY`, optionally followed by a revision. The command reports declared prior use by name or revision. No match calls for a further provenance and overlap check. Current terms, discussion notices and release metadata must be reviewed separately before any data access.",
        ""])
    value="\n".join(text)
    if check:
        require(OUTPUT.read_text(encoding="utf8")==value,"Regenerate SOURCE_REGISTER.md")
    else:
        OUTPUT.write_text(value,encoding="utf8",newline="\n")
    print(summary+f", plus {len(CHECKPOINTS)} model identifiers.")


def lookup(repo,pin=None):
    rows,used,linked=audit()
    hits=[]
    for k,(name,revision) in rows.items():
        if name.casefold()==repo.casefold() or pin==revision:
            hits.append(k)
            why="same revision" if pin==revision else ("same name, check changed revision" if pin else "same name")
            kind="studies "+" ".join(sorted(linked[k])) if k in linked else (
                 "metadata only" if k=="parent" else "model")
            print(why,name,revision,kind,"adapters",",".join(used[k]))
    if not hits:
        print("No match in the declared inventory. Prior use and independence are unverified.")
    return hits


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    choose=parser.add_mutually_exclusive_group()
    choose.add_argument("--check",action="store_true")
    choose.add_argument("--lookup",nargs="+",metavar="REPOSITORY_OR_REVISION")
    opts=parser.parse_args()
    if opts.lookup:
        if len(opts.lookup)>2:
            parser.error("Supply the repository and optionally a revision.")
        lookup(*opts.lookup)
    else:
        build(opts.check)
