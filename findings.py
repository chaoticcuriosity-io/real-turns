"""Derive one independently rerunnable aggregate value per published summary.

The summaries were composed with access to results. They are an index to the
reports, not a new family of preregistered statistical tests.
"""
import csv
from decimal import Decimal
from io import StringIO
from pathlib import Path
import re

from finding_rows import ENTRIES

ROOT = Path(__file__).resolve().parent
LABELS = {
    "observed": "Measured result",
    "met": "Criterion met",
    "missed": "Criterion missed",
    "mixed": "Mixed evidence",
    "open": "Insufficient evidence",
    "audit": "Method check",
    "pending": "Pending",
}
FIELDS = ("study", "section", "topic", "question", "design", "status", "summary",
          "limitation", "report", "source_table", "row_filter", "operation",
          "checked_value", "rows_used", "record_commit", "protocol", "program")


def insist(test, message):
    if not test:
        raise ValueError(message)


def select(stem, query):
    insist(re.fullmatch(r"[a-z0-9_]+", stem), "Invalid table name")
    with (ROOT / "results" / (stem + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        data = csv.DictReader(f)
        rows = list(data)
        fields = set(data.fieldnames)
    seen = set()
    for term in query.split():
        name, raw = term.split("=")
        values = raw.split(",")
        insist(name in fields and name not in seen and all(values), "Invalid filter " + term)
        seen.add(name)
        previous = rows
        rows = [r for r in previous if r[name] in values]
        insist(set(values) == {r[name] for r in rows}, f"{stem} has no match for {term}")
    insist(rows, "Empty selection in " + stem)
    return rows


def calculate(rows, operation):
    if operation == "count":
        return str(len(rows))
    how, column = operation.split(":")
    if how == "complement":
        numerator, denominator = column.split("/")
        insist(len(rows) == 1, "Ratio requires one row")
        a, b = Decimal(rows[0][numerator]), Decimal(rows[0][denominator])
        insist(0 <= a <= b and b > 0, "Outside the unit interval")
        return f"{100 * (1 - a / b):,.1f}"
    numbers = [Decimal(r[column]) for r in rows]
    insist(all(x.is_finite() for x in numbers), "Nonfinite value")
    if how in ("round2", "onepct", "one"):
        insist(len(rows) == 1, f"{operation} requires one row, got {len(rows)}")
    if how == "round2":
        return f"{numbers[0]:,.2f}"
    if how in ("onepct", "minpct"):
        return f"{min(numbers) * 100:,.1f}"
    if how in ("positive", "negative"):
        return str(sum((x > 0 if how == "positive" else x < 0) for x in numbers))
    number = {"one": lambda v: v[0], "max": max, "sum": sum}[how](numbers)
    insist(number == int(number), "Nonintegral count")
    return f"{number:,.0f}"


def finding(item, section, topic):
    code, sha, plan, program, report, _, scope, question = item
    status, template, limit, *spec = ENTRIES[code]
    measured = (ROOT / (report + ".md")).is_file()
    insist(status in LABELS and (status == "pending") != measured, f"Stale status {code}")
    insist(len(spec) == 4 * int(measured) and template.count("@") == int(measured),
           f"Incomplete summary {code}")
    report_path = source = query = op = value = used = ""
    if measured:
        stem, query, op, expected = spec
        report_path = report + ".md"
        source = "results/" + stem + ".csv"
        rows = select(stem, query)
        used = str(len(rows))
        value = calculate(rows, op)
        insist(value == expected, f"Study {code} {stem} {op} expected {expected}, got {value}")
    plan_path = ("" if plan.isupper() else "protocols/") + plan + ".md"
    row = (code, section, topic, question, scope, status, template.replace("@", value),
           limit, report_path, source, query, op, value, used, sha, plan_path, program + ".py")
    insist(all("\n" not in x and not x.startswith(("=", "+", "@", "-", "\t")) for x in row),
           "Unsafe cell in study " + code)
    return dict(zip(FIELDS, row, strict=True))


def collect(groups):
    records = {}
    stream = StringIO()
    writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
    writer.writeheader()
    for section, topic, items in groups:
        for item in items:
            code = item[0]
            insist(code not in records, "Duplicate question " + code)
            try:
                records[code] = finding(item, section, topic)
            except Exception as exc:
                raise ValueError(f"Recheck study {code}") from exc
            writer.writerow(records[code])
    insist(set(ENTRIES) == set(records), "Orphan summary")
    return records, stream.getvalue()
