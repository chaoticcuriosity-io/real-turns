"""One-shot reproduction using locally verified weights. No upload or scheduled tasks."""
from pathlib import Path
import os
import subprocess
import sys
import concurrent.futures

from freeze import verify
from sources import P, load
from transfer import PROJECTS, WORK


def step(script, *args):
    name = "_".join((script,) + args)
    print("Running", name, flush=True)
    with (WORK / (name + ".log")).open("w", encoding="utf8") as log:
        job = subprocess.run([sys.executable, "-u", script + ".py", *args],
                             stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONUTF8": "1", "PYTHONHASHSEED": "0"})
    if job.returncode:
        raise RuntimeError(f"Local phase {name} failed. Inspect private logs locally.")


def local(job, model):
    from infer import Engine
    from screen import screen
    from units import annotate
    from monitor import run
    from supplement import compare
    engine = Engine(model)
    for key in PROJECTS:
        if job == "screen":
            screen(key, model, "transfer", engine)
        elif job == "refs":
            annotate(key, "transfer", model, engine)
        elif job == "monitor":
            run(key, "transfer", engine)
            compare(engine, key, "transfer", attribution=True)
        else:
            raise ValueError(job)


def remote_refs():
    for key in PROJECTS:
        step("spark", key, "transfer")
        step("units", "prep", key, "transfer")
    for key in PROJECTS:
        step("spark", key, "transfer", "review")


def compute(extra=True):
    if extra:
        step("transfer", "--fetch")
        for model in ("q7", "m7"):
            step("factorial", model)
    for model in ("q7", "m7"):
        step("run_phase2", "screen", model)
    # The Spark and the workstation are different devices. Serialize local GPU jobs.
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        remote = pool.submit(remote_refs)
        for model in ("q1", "phi"):
            step("transfer_score", model)
        remote.result()
    for model in ("q7", "m7"):
        step("run_phase2", "refs", model)
    for key in PROJECTS:
        step("units", "finish", key, "transfer")
    step("run_phase2", "monitor", "q1")
    for model in ("q1", "phi"):
        step("factorial", model)


if __name__ == "__main__":
    verify()
    command = sys.argv[1:]
    if command in [["--compute"], ["--after-pilot"]]:
        compute(command == ["--compute"])
    elif len(command) == 2 and command[0] in {"screen", "refs", "monitor"}:
        local(*command)
    else:
        raise SystemExit("Use --compute after completing the original study")
