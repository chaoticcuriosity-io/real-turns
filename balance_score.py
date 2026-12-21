"""Protocol 04. Matched, complete 96-display panels on the two transfers."""
import sys
from factorial import WORK, ALL, batch_score, prompts, reader
from freeze import verify
from sources import save
from supplement import structural
from transfer import PROJECTS


def score(model):
    verify()
    engine = reader(model)
    for k, n in zip(PROJECTS, [29, 135]):
        idx, obs = structural(k, "transfer")
        cases = [c for c in obs if c["kind"] == "tool" and c["tier"] == "clean"]
        assert len(cases) == n
        templates = {c["id"]: prompts(idx, c) for c in cases}
        stem = f"balance_{k}_{model}"
        panel = batch_score(engine, cases, templates, ALL, range(4), stem)
        save(WORK / (stem + ".json"), panel)
        print("complete", k, model, n, "cases", len(ALL)*4, "formats", flush=True)


if __name__ == "__main__":
    score(sys.argv[1])
