"""Exercise the post-reconstruction imports without any conversation or rating data.

Only the empty directory structure is made. Run with Python 3.12+.
"""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def run():
    root = Path(__file__).resolve().parent
    with TemporaryDirectory(prefix="real-turns-imports-") as work:
        code = """
from contextlib import chdir
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0, sys.argv[1])
import blind_monitor
from sources import P

P.mkdir(exist_ok=True)
with TemporaryDirectory(dir=P.resolve()) as folder:
    with chdir(folder):
        (P/"phase2").mkdir(parents=True)
        import independent_review
        import transfer
        assert transfer.WORK.is_dir()

assert not (P/"phase2").exists()
import independent_ratings
import blind_errors
import relevance_scores
import relevance_ratings
assert not (P/"phase2"/"menu").exists()
assert not any(p.is_file() for p in P.rglob("*"))
"""
        result = subprocess.run(
            [sys.executable, "-B", "-I", "-S", "-c", code, str(root)],
            cwd=work, capture_output=True, stdin=subprocess.DEVNULL, timeout=45)
        if result.returncode:
            raise RuntimeError("Check the independent imports after leaving the temporary source build")
    print("Verified fresh analyst imports after temporary reconstruction. No observation files used.")


if __name__ == "__main__":
    run()
