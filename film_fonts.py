"""Fetch and verify the three open type families used in the animated film."""
import argparse
from io import BytesIO
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

TARGET=Path(__file__).resolve().parent/"output"/"film"/"fonts"
REVISION="ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9"
ASSETS=[
    ("dmsans","DMSans[opsz,wght].ttf",
     "8cd08d97e89c24d0aa92edd2f0f4c8ee6195eee9b7c9f154865a58b02f0c1c0d",
     "9af36190332437f5ecd09974de43c1f7c77a310a996cdd8ceb25628b458840e1",(500,600,700)),
    ("sourceserif4","SourceSerif4[opsz,wght].ttf",
     "97b2d4da6e3cb494b5a1e66ae176914d852ccabef49e0c02c0df25f3e39aca0b",
     "5f94c3fd3a23131a417ab5a0c8452de57e70c3cfb9f604d88241f7065ebf9fd9",(500,600)),
    ("ibmplexmono","IBMPlexMono-Medium.ttf",
     "a9b4c49bb299e05b5f6c481e7fb5e78943d2793249a0c8874ab574a2d1ea6755",
     "7e6b2818edbd8f6a01ae80641cc8f16a51080d08fb4e532be3a0b6f74adb07da",()),
]

def install(root=TARGET,offline=False):
    root.mkdir(exist_ok=True,parents=True)
    for family,filename,expected,copyright_hash,weights in ASSETS:
        for name,digest in [("OFL.txt",copyright_hash),(filename,expected)]:
            dest=root/(family+"-OFL.txt" if name=="OFL.txt" else filename)
            if dest.exists():bits=dest.read_bytes()
            elif offline:raise FileNotFoundError(name)
            else:
                url=f"https://raw.githubusercontent.com/google/fonts/{REVISION}/ofl/{family}/"+quote(name)
                with urlopen(url,timeout=60) as src:bits=src.read(4*1024*1024)
            if sha256(bits).hexdigest()!=digest:raise ValueError("Asset mismatch for "+dest.name)
            if not dest.exists():dest.write_bytes(bits)
        if weights:
            with TTFont(root/filename,recalcTimestamp=False) as font:
                for w in weights:
                    variant=instantiateVariableFont(font,{"opsz":30,"wght":w},inplace=False)
                    variant.recalcTimestamp=False
                    buf=BytesIO()
                    variant.save(buf)
                    source=buf.getvalue()
                    target=root/f"{family}-{w}.ttf"
                    if not target.exists() or source!=target.read_bytes():
                        target.write_bytes(source)
        print(family,"verified",flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--offline",action="store_true",help="Only use cached, verified font sources")
    install(offline=p.parse_args().offline)
