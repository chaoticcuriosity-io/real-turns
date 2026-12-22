"""Self-contained entry point for the Real Turns first-applicable review kit.

In the extracted kit use Python 3.12 with -I -B -S. Verify the origin of the
archive before running code. A manifest cannot authenticate its own source.
Only --prepare needs network access. Never supply a review export to this tool.
"""
from contextlib import chdir, redirect_stderr, redirect_stdout
from hashlib import sha256
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
STAGE = "setup"
FILES = """design.py events.py factorial.py freeze.py independent_review.py infer.py
ledger.py models.py monitor.py notice_snapshot.py relevance_paths.py replay_branches.py
replay_transfer.py review_overlap.py small_sources.py sources.py split.py supplement.py
transfer.py transfer_audit.py transition_audit.py transition_sources.py viewer.py
PLAN.md ranges.py requirements.txt screen.py spark.py units.py wildchat.py
lock.json relevance.html relevance.js""".split()


def need(condition):
    if not condition:
        raise ValueError("Check failed")


def local(path):
    need(not path.is_symlink() and not path.is_junction() and path.resolve(strict=True) == path)


def inventory():
    global STAGE
    STAGE = "kit integrity"
    specs = ROOT / "SHA256SUMS"
    local(specs)
    need(specs.is_file() and specs.stat().st_size < 32000)
    local(ROOT / "code")
    need({p.name for p in (ROOT / "code").iterdir()} == set(FILES))
    wanted = {f"code/{name}" for name in FILES} | {"prepare.py", "instructions.html", "REVISION"}
    seen = set()
    for row in specs.read_text(encoding="ascii").splitlines():
        digest, name = row.split("  ", 1)
        need(name in wanted and name not in seen and re.fullmatch("[a-f0-9]{64}", digest))
        seen.add(name)
        path = ROOT / name
        local(path)
        need(path.is_file() and sha256(path.read_bytes()).hexdigest() == digest)
    need(seen == wanted)
    need(re.fullmatch("[a-f0-9]{40}\n", (ROOT / "REVISION").read_text(encoding="ascii")))


def reconstruct(root):
    # Start in a new private directory, before importing any module
    # whose original data paths are relative to the working directory.
    global STAGE
    out = sys.stdout
    STAGE = "loading verified programs"
    sys.path.insert(0, str(ROOT / "code"))
    with TemporaryDirectory(dir=root, prefix="inputs-") as folder:
        need(Path(folder).resolve().parent == root)
        with chdir(folder), open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
            import notice_snapshot as notices
            import relevance_paths as assessment
            import replay_transfer as source
            STAGE = "source and discussion metadata"
            print("Checking the public sources and notices.", file=out, flush=True)
            notices.review_check()
            STAGE = "pinned releases and source integrity"
            print("Preparing the records in local temporary storage.", file=out, flush=True)
            source.prepare_releases()
            STAGE = "selection and ordering"
            data, meta = assessment.construct()
            assessment.verify(data, meta)
            # Only the two public templates live under code/. Sources and
            # any derived material stay in the private temporary folder.
            with chdir(ROOT / "code"):
                page = assessment.page(data).encode("utf-8")
            STAGE = "final source notice check"
            notices.review_check()
            # Record no scores, retrieval results, analyst index, raw source
            # copy or event trace in the output directory.
            for m in list(sys.modules.values()):
                path = getattr(m, "__file__", None)
                if path and Path(path).resolve().is_relative_to(ROOT):
                    need(Path(path).resolve() in {ROOT / "prepare.py"} |
                         {ROOT / "code" / f for f in FILES if f.endswith(".py")})
    return page


def main(args):
    global STAGE
    if (sys.version_info < (3,12) or not __debug__ or not sys.flags.isolated or
            not sys.flags.no_site or not sys.dont_write_bytecode or
            args not in (["--check"], ["--prepare"])):
        raise SystemExit("Use Python 3.12+ and python -I -B -S prepare.py --check or --prepare.")
    inventory()
    print("Kit files match the enclosed manifest.", flush=True)
    if args == ["--check"]:
        return
    STAGE = "new private folder"
    place = ROOT / "private"
    place.mkdir(mode=0o700, exist_ok=True)
    local(place)
    need(not any(place.iterdir()))
    page = reconstruct(place)
    STAGE = "saving the private page"
    local(place)
    need(not any(place.iterdir()))
    target = place / "relevance_tool.html"
    with target.open("xb") as f:
        need(f.write(page) == len(page))
    local(target)
    need(target.read_bytes() == page)
    print("Ready. Disconnect and open only private/relevance_tool.html in your offline browser.")
    print("Keep this file and all exports private. Review decisions are never sent.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Exception, KeyboardInterrupt) as exc:
        import traceback
        line_numbers = [(Path(frame.filename).name,frame.lineno)
                        for frame in traceback.extract_tb(exc.__traceback__)
                        if Path(frame.filename).name in {"prepare.py", *FILES}]
        print("Stopped during", STAGE + ".", type(exc).__name__, file=sys.stderr)
        print("Program locations", line_numbers, file=sys.stderr)
        print("Do not open partial files. Keep any remaining temporary data private.", file=sys.stderr)
        raise SystemExit(1) from None
