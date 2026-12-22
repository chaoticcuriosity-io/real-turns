"""Recompute a release in a private, throwaway checkout with empty results.

Run from a trusted release with the pinned environment and the local input
and score caches already present. This is not a downloader, source-license
review or model replication. Neither records nor unmasked results are staged.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
RAW=("pi","tc","mono","excel","julien","openhands")
SAVED=("chat","direction","earlier","fidelity","governing","limit","linkage",
       "offers","one_word","phase2","recordings","rule_reading","seven",
       "structure","visibility","matched_chat","correction_words","all_positions","alarm_transitions","list_changes","lexical_change","shared_screen","script_query","restore_latest","monitor_states","relevance",
       "proposal_screen","cue_visibility","action_order")
MODEL=("q1","q7","m7","phi")
# Ignore local HTML, exports, external reviews, model weights and worker logs.
ROOT_INPUTS=set("""branch_replay chat_cases collection_discovery cutoffs
next_request permission_shapes permission_audit permission_settings
m7_verified observability_counts order_phi order_phi_cache order_q1 order_q1_cache phi_verified
precision_phi precision_q1 q1_verified q7_verified structure wc_files""".split())
for prefix in RAW+("mcp","auto","computer","nes","queue","hud","symphony","kobold","slides","tui","glass","pinet"):
    ROOT_INPUTS.update(prefix+"_"+k for k in ("events","files","flow","groups","smoke_flow","split"))
    for part in ("dev","test","external","transfer"):
        ROOT_INPUTS.update(prefix+"_"+part+"_"+k for k in (
            "audit","cases","classified_windows","jobs","llama_screen","m7_ref","m7_screen","matched",
            "neighbors","phi_sensitivity","phi_sensitivity_cache","q1","q1_attribution",
            "q1_attribution_cache","q1_sensitivity","q1_sensitivity_cache","q32_ref","q7_ref",
            "q7_screen","scores","windows"))
SAFENAME=re.compile(r"[A-Za-z0-9_.-]{1,105}")
PUBLIC=re.compile(r"[a-z0-9_]+\.(?:csv|svg)")
SKIP_REVIEW=re.compile(r"(^|[_-])(private|reviews?|answers?|responses?|human|submission|exported)([_-]|$)",re.I)


def require(ok,message):
    if not ok:
        raise RuntimeError(message)


def save_file(src,dst,root):
    if src.is_symlink() or src.resolve()!=src.absolute() or not src.resolve().is_relative_to(root):
        raise RuntimeError("Unexpected redirect in the input cache")
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src,dst)


def local_inputs(root,folder):
    require(root.is_dir() and (root/"pi_split.json").is_file(),"Need the original protected cache")
    folder.mkdir()
    for src in root.glob("*.json"):
        name=src.stem
        if name not in ROOT_INPUTS:
            continue
        if SAFENAME.fullmatch(src.name) and not SKIP_REVIEW.search(name):
            save_file(src,folder/src.name,root)
    for group in RAW+SAVED+MODEL:
        base=root/group
        if not base.is_dir():
            continue
        for src in base.rglob("*"):
            if not src.is_file():
                continue
            rel=src.relative_to(base)
            if any(not SAFENAME.fullmatch(k) or k.startswith(".") for k in rel.parts):
                continue
            if src.name in ("prior_counts_private.json","visibility_counts_private.json","blind_packet.json","chronology.json",
                             "union_tool.json","union_text.json","audit_tool.json","audit_text.json",
                             "evidence_audit.json","position_codes_tables.json","binding_original.json"):
                continue
            if group in RAW:
                if src.suffix:
                    continue
            elif group in MODEL:
                if src.suffix not in (".json",".txt",".model"):
                    continue
            elif group=="relevance":
                if len(rel.parts)!=1 or not re.fullmatch(r"(mono|excel)_(ABCD|DCBA)\.json",src.name):
                    continue
            elif group=="action_order":
                setup=(len(rel.parts)==1 and re.fullmatch(r"(q1|phi|q7|m7)_inputs\.json",src.name))
                scores=(len(rel.parts)==2 and rel.parts[0] in MODEL and
                        re.fullmatch(r"(grid|again)_[0-9]{3}\.json",src.name))
                if not (setup or scores):
                    continue
            elif group=="monitor_states":
                if len(rel.parts)!=2 or rel.parts[0] not in ("q1","phi"):
                    continue
                if not re.fullmatch(r"(pilot|mono|excel)[0-9]{3}\.npz",src.name):
                    continue
            elif src.suffix!=".json" or SKIP_REVIEW.search(src.stem):
                continue
            save_file(src,folder/group/rel,root)


def canonical(path):
    return path.read_bytes().replace(b"\r\n",b"\n").removeprefix(b"\xef\xbb\xbf")


def copy_code(repo,target,env):
    # Only local source files. Initialize an index before adding any private input
    # so the original pilot's "no private files tracked" test is informative.
    tracked=[]
    inventory=subprocess.run(["git","-c","safe.directory="+repo.as_posix(),"ls-files","-z"],cwd=repo,env=env,
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    require(inventory.returncode==0 and b"program.py\x00" in inventory.stdout,"Use a trusted Git checkout")
    names=set(inventory.stdout.decode("utf8").strip("\x00").split("\x00"))
    require(not any(k.startswith(("private/","node_modules/",".venv/")) for k in names),"Private files in Git index")
    for src in repo.iterdir():
        if src.name not in names:
            continue
        if src.is_file() and src.suffix in (".cjs",".js",".py",".json",".md",".txt",".html"):
            require(SAFENAME.fullmatch(src.name) and not src.is_symlink(),"Check checkout filenames")
            if src.suffix==".json" and src.name not in ("lock.json","package.json","package-lock.json"):
                continue
            save_file(src,target/src.name,repo)
            tracked.append(src.name)
    require("program.py" in tracked and "study.py" in tracked,"Missing public programs")
    for args in (["init","-q"],["-c","core.autocrlf=false","add","--",*sorted(tracked)]):
        run=subprocess.run(["git","-c","safe.directory="+target.as_posix(),*args],cwd=target,env=env,
           stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        require(run.returncode==0,"Local clean-index check failed")
    (target/"results").mkdir()
    require(not any((target/"results").iterdir()),"Expected an empty results folder")


def stage(target,env,*args):
    # A detailed exception can contain an opaque key or data. Keep it in the
    # transient local directory. Only a public script name is printed.
    with (target/"private"/"root-stage.log").open("wb") as dst:
        r=subprocess.run([sys.executable,"-u",*args],cwd=target,env=env,
                         stdin=subprocess.DEVNULL,stdout=dst,stderr=subprocess.STDOUT)
    if r.returncode:
        log=(target/"private"/"root-stage.log").read_text(encoding="utf8",errors="replace")
        failed=re.findall(r"(?m)^(?:Running|Stage) ([a-zA-Z0-9_.-]{1,95})\s*$",log)
        last=failed[-1] if failed else args[0]
        raise RuntimeError("Stopped during "+last+". Check the protected caches and instructions locally.")
    print("Finished",args[0],flush=True)


def compare(repo,target):
    folder=target/"results"
    official=repo/"results"
    want={x.name for x in official.iterdir() if PUBLIC.fullmatch(x.name)}
    got={x.name for x in folder.iterdir() if PUBLIC.fullmatch(x.name)}
    require(len(got)==len(list(folder.iterdir())),"Unexpected file type in results")
    require(len(want)==len(list(official.glob("*.csv")))+len(list(official.glob("*.svg"))),
            "Check all published CSV and SVG names")
    if got-want:
        raise RuntimeError("Uncatalogued outputs. Check the study version locally.")
    if want-got:
        raise RuntimeError("Missing tables or figures: "+", ".join(sorted(want-got)))
    require(want,"Empty published tree")
    unequal=[k for k in sorted(want) if canonical(folder/k)!=canonical(official/k)]
    require(not unequal,"Different results after normalization: "+", ".join(unequal))
    n=sum(x.endswith(".csv") for x in want)
    print("Matched",n,"CSV files and",len(want)-n,"SVG files after disclosure checks and text normalization.")


def discard(folder,parent):
    import stat
    require(folder.resolve()==folder and folder.parent==parent and folder.name.startswith("rebuild-")
            and parent.resolve()==parent and parent==ROOT/"private","Check scratch directory before removal")
    def allow_local_git(action,name,error):
        target=Path(name).resolve()
        if not (isinstance(error,PermissionError) and target.is_file() and
                target.is_relative_to(folder/".git"/"objects") and
                not target.stat().st_mode & stat.S_IWRITE):
            raise error
        # Windows may mark loose, disposable Git objects as read-only.
        target.chmod(stat.S_IWRITE|stat.S_IREAD)
        action(name)
    shutil.rmtree(folder,onexc=allow_local_git)


def run(cache):
    # Reserve a temporary directory below this trusted project's ignored private/.
    parent=(ROOT/"private")
    parent.mkdir(exist_ok=True)
    require(parent.resolve().parent==ROOT and parent.resolve()==parent,"Unexpected workspace redirect")
    require((ROOT/"node_modules"/"jsdom").is_dir(),"Install the locked JS test packages locally")
    env={**os.environ,"PYTHONUTF8":"1","PYTHONHASHSEED":"0","PYTHONDONTWRITEBYTECODE":"1",
        "NODE_PATH":str(ROOT/"node_modules"),"OMP_NUM_THREADS":"2","OPENBLAS_NUM_THREADS":"2",
        "MKL_NUM_THREADS":"2","CUDA_VISIBLE_DEVICES":"-1","HF_HUB_OFFLINE":"1",
        "TRANSFORMERS_OFFLINE":"1","HF_HUB_DISABLE_TELEMETRY":"1","HF_HUB_DISABLE_IMPLICIT_TOKEN":"1"}
    # Avoid inherited repository overrides in the transient directory.
    for k in ("GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE","GIT_COMMON_DIR","GIT_OBJECT_DIRECTORY"):
        env.pop(k,None)
    folder=Path(tempfile.mkdtemp(dir=parent,prefix="rebuild-"))
    require(folder.parent==parent and folder.resolve()==folder,"Unsafe temporary workspace")
    try:
        copy_code(ROOT,folder,env)
        local_inputs(cache,folder/"private")
        print("Protected input copy ready. No preexisting results.",flush=True)
        # A tripwire, not an OS-level sandbox. Node tests execute only trusted template JS.
        control=folder/"control"
        control.mkdir()
        (control/"sitecustomize.py").write_text(
            "import sys\n"
            "def check(event,args):\n"
            " if event in ('socket.connect','socket.getaddrinfo','urllib.Request','http.client.connect'):\n"
            "  raise RuntimeError('No network requests in offline reconstruction')\n"
            "sys.addaudithook(check)\n",encoding="utf8")
        env["PYTHONPATH"]=str(control)
        stage(folder,env,"program.py","--offline")
        stage(folder,env,"public_counts.py","--apply")
        stage(folder,env,"public_counts.py")
        compare(ROOT,folder)
    finally:
        require(folder.resolve()==folder and folder.parent==parent and folder.name.startswith("rebuild-"),
                "Check the temporary workspace before cleanup")
        discard(folder,parent)


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Python assertions must be enabled")
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--cache",default=ROOT/"private",type=Path)
    try:
        run(args.parse_args().cache.resolve())
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from None
    except Exception as exc:
        raise SystemExit("Reconstruction halted with "+type(exc).__name__+". Check the protected cache locally.") from None
