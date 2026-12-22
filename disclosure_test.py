"""Test the published controls using original local aggregates. No cases are loaded.

Run from the corrected public checkout. The argument names the unfiltered
results directory from a separate private reconstruction. No files are written.
"""
import argparse
from pathlib import Path
from unittest.mock import patch

import public_counts as policy


def test(originals):
    folder=Path(__file__).resolve().parent/"results"
    if folder.resolve()==originals.resolve():
        raise ValueError("A separate unfiltered directory is required")
    policy.run(folder,False)
    clean={}
    raw={}
    for name in sorted(policy.RELEASE):
        clean[name]=policy.read(folder/(name+".csv"))
        raw[name]=policy.read(originals/(name+".csv"))
        expected=[policy.mask(name,r) for r in raw[name]]
        if clean[name]!=expected or raw[name]==expected:
            raise ValueError("Check reconstruction and disclosure version for "+name)
    rejected=0
    # The replacement reader keeps the original values in memory. Each
    # trial alters only one distributed cell with its actual original.
    with patch.object(policy,"read",lambda path:clean[path.stem]):
        for name,rows in clean.items():
            for row,source in zip(rows,raw[name],strict=True):
                for key,value in source.items():
                    saved=row[key]
                    if value==saved:
                        continue
                    row[key]=value
                    try:
                        policy.run(folder,False)
                    except ValueError as exc:
                        if str(exc)!="Unmasked public table "+name:
                            raise
                        rejected+=1
                    else:
                        raise ValueError("Uncaught restoration in "+name)
                    finally:
                        row[key]=saved
    if rejected!=1028:
        raise ValueError("Unexpected number of changed cells. Reassess the release.")
    print("Reconstructed all ten tables. Rejected all",rejected,"individual restorations.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--originals",type=Path,required=True)
    test(cli.parse_args().originals)
