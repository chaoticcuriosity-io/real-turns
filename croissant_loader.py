"""Optional MLCommons loader check on the published CSV files only.

Run as its own process. The reader is never asked to connect to a service.
"""
import math
import os
import sys
import time


def offline(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto"):
        raise RuntimeError("Only local copies of the released CSVs are allowed")


def compare(record, reference, fields):
    if record.keys() != {f.id for f in fields}:
        return "field set"
    for f, want in zip(fields, reference, strict=True):
        got = record[f.id]
        if want == "":
            if got is not None:
                return f.name+" (missing value)"
            continue
        if isinstance(got, bytes):
            got = got.decode("utf8")
        if isinstance(got, str):
            if got != want:
                return f.name+" (string)"
        elif got is None or isinstance(got, bool):
            return f.name+" (unexpected null or Boolean)"
        elif isinstance(got, int):
            if int(want) != got:
                return f.name+" (integer)"
        elif not math.isfinite(float(got)) or not math.isclose(float(got), float(want),
                                                               rel_tol=1e-13, abs_tol=1e-15):
            return f.name+" (numeric)"
    return ""


def main():
    sys.addaudithook(offline)
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import mlcroissant as mlc
    from croissant_export import BASE, CONTEXT, OUTPUT, check, read, sources, validate
    started = time.perf_counter()
    check(mlc.Rdf().context == CONTEXT, "Library context differs from the pinned edition")
    stats = validate()
    names = {x.removesuffix(".csv").split("/")[-1].lower(): x for x in sources()}
    mapping = {"csv_"+k:str(BASE/name) for k, name in names.items()}
    dataset = mlc.Dataset(jsonld=str(OUTPUT), mapping=mapping)
    for attribute in ("data_collection", "data_collection_raw_data", "data_collection_missing_data",
                      "data_preprocessing_protocol", "data_annotation_protocol", "machine_annotation_tools",
                      "data_use_cases", "data_biases", "data_limitations", "personal_sensitive_information",
                      "data_social_impact", "data_release_maintenance_plan", "license", "creators", "version"):
        check(getattr(dataset.metadata, attribute), "Missing metadata property "+attribute)
    records = {r.id:r for r in dataset.metadata.record_sets}
    check(records.keys() == names.keys() and len(names) == stats["files"], "Unexpected record sets")
    check(len(dataset.metadata.distribution) == len(names), "Missing file information")
    print("Validated metadata in", round(time.perf_counter()-started, 1), "seconds.", flush=True)
    total = fields = 0
    for i, (key, name) in enumerate(names.items(), 1):
        _, header, rows = read(name)
        columns = records[key].fields
        check([c.name for c in columns] == header, "Field order "+name)
        fields += len(columns)
        for j, (record, reference) in enumerate(zip(dataset.records(key), rows, strict=True), 1):
            issue = compare(record, reference, columns)
            if issue:
                raise ValueError(f"Mismatch in {name} row {j}, {issue}")
            total += 1
        if i in (1, 10) or i % 50 == 0:
            print("Checked", i, "of", len(names), "tables in", round(time.perf_counter()-started, 1),
                  "seconds.", flush=True)
    check(total == stats["rows"] and fields == stats["fields"], "Coverage mismatch")
    print("Re-read", total, "rows in", len(names), "tables with", fields, "fields.")
    print("Elapsed seconds", round(time.perf_counter()-started,1))


if __name__ == "__main__":
    main()
