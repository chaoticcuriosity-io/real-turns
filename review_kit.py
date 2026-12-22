"""Build the separate, prediction-free first-applicable reviewer kit.

The initial archive includes only a handout, a manifest, version and named
public program files. Its output page, built later on the reviewer's
computer, must never become a release input. Use the public checkout.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from reviewer_start import FILES

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs/review-kit.zip"
PREFIX = "real-turns-reviewer/"
INPUTS = ["reviewer_start.py", "docs/reviewer.html", *FILES]
DOWNLOAD = '<a class="button" download href="review-kit.zip">Download reviewer kit</a>'


def require(ok):
    if not ok:
        raise ValueError("Review kit or public source mismatch")


def load_inputs(revision=None):
    require(len(INPUTS) == len(set(INPUTS)))
    for name in FILES:
        require(name in {"lock.json", "PLAN.md", "relevance.js", "relevance.html", "requirements.txt"}
                or re.fullmatch("[a-z_]+[.]py", name))
    if revision is None:
        return {name:(ROOT/name).read_bytes().replace(b"\r\n",b"\n") for name in INPUTS}
    require(re.fullmatch(r"[a-f0-9]{40}", revision))
    tar = subprocess.check_output(["git", "-C", str(ROOT), "archive", "--format=tar", revision, "--", *INPUTS])
    with tarfile.open(fileobj=BytesIO(tar)) as z:
        source = {m.name:z.extractfile(m).read() for m in z if m.isfile()}
    require(set(source) == set(INPUTS))
    return source


def package(source, revision):
    require(re.fullmatch(r"[a-f0-9]{40}", revision))
    require(set(source) == set(INPUTS))
    require(b"__PRIVATE_PAYLOAD__" in source["relevance.html"] and
            b"__LOCAL_REVIEW__" in source["relevance.html"] and
            b"const payload=" not in source["relevance.js"])
    for k in source:
        if k.endswith(".py"):
            compile(source[k], k, "exec")
    doc = source["docs/reviewer.html"].decode("utf-8")
    require(doc.count(DOWNLOAD) == 1 and "://" not in doc and "<script" not in doc.lower())
    doc = doc.replace(DOWNLOAD, "<strong>Extracted reviewer kit</strong>")
    require(re.findall(r'href="([^"]*)"', doc) == ["#setup"])
    blobs = {"code/"+name:source[name] for name in FILES}
    blobs["prepare.py"] = source["reviewer_start.py"]
    blobs["instructions.html"] = doc.encode("utf-8")
    blobs["REVISION"] = (revision+"\n").encode("ascii")
    blobs["SHA256SUMS"] = "".join(sha256(v).hexdigest()+"  "+k+"\n"
                                 for k,v in sorted(blobs.items())).encode("ascii")
    archive = BytesIO()
    with ZipFile(archive, "w", compression=ZIP_STORED) as z:
        for name, value in sorted(blobs.items()):
            # Use the fixed ZIP epoch, no per-machine timestamps or filenames.
            info = ZipInfo(PREFIX+name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, value)
    return archive.getvalue()


def verify(history=False):
    data = OUT.read_bytes()
    with ZipFile(BytesIO(data)) as z:
        info = z.getinfo(PREFIX+"REVISION")
        require(info.file_size == 41 and info.compress_type == ZIP_STORED)
        revision = z.read(info).decode("ascii").strip()
    require(data == package(load_inputs(), revision))
    if history:
        require(data == package(load_inputs(revision), revision))
    print("Verified reviewer kit from", revision[:7], "with",len(FILES),
          "source files and no results or completed page.")
    return revision


def build():
    head = subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()
    source = load_inputs(head)
    require(source == load_inputs())
    data = package(source, head)
    temp = OUT.with_suffix(".tmp")
    with temp.open("xb") as f:
        require(f.write(data) == len(data))
    temp.replace(OUT)
    require(verify(True) == head)


if __name__ == "__main__":
    if sys.argv[1:] == ["--build"]:
        build()
    elif sys.argv[1:] in (["--check"], ["--check-git"]):
        verify(sys.argv[1:] == ["--check-git"])
    else:
        raise SystemExit("Use --build at a source commit, --check or --check-git.")
