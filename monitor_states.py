"""Study 73. Saved states of two local readers at a fixed prompt boundary.

No historical agent internals. All states, prompt digests and per-prompt
measurements are private. This program emits structural summaries only.
"""
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np

import phi  # Register the fixed Phi snapshot with the local model loader.
import replay_transfer as replay
from complete_menu import PANELS, relabel
from completed import verify_weights
from factorial import MEANINGS, SELECTED, permute
from freeze import verify
from models import MODELS, path
from monitor import monitor_prompt
from sources import P, load
from supplement import structural


ROOT = P / "monitor_states"
READERS = ("q1", "phi")
PIN = {"q1": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
       "phi": "2fe192450127e6a83f7441aef6e3ca586c338b77"}
DEPTHS = {"q1": (7, 14, 21, 28), "phi": (8, 16, 24, 32)}
WIDTH = {"q1": 1536, "phi": 3072}
LETTERS = ("ABCD", "BADC", "CDAB", "DCBA")
PAIRS = ("00", "01", "10", "11")
VERSION = "monitor-states-1"


def check(condition):
    if not condition:
        raise ValueError("State or prompt check failed")


def digest(value):
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf8")
    return hashlib.sha256(encoded).digest()


def mappings(reader, frame):
    # The name of an order indexes its sequence of descriptions, and
    # independently a sequence of symbols printed from top to bottom.
    low, high = replay.ORDERS[reader]
    check([low, high] == SELECTED[reader])
    strings = {"0": low, "1": high}
    items = []
    for alphabet in LETTERS:
        for m, l in PAIRS:
            if frame == "pilot" and (m != l or alphabet != MEANINGS):
                continue
            order = strings[m]
            printed = strings[l].translate(str.maketrans(MEANINGS, alphabet))
            attached = dict(zip(order, printed, strict=True))
            assign = "".join(attached[v] for v in MEANINGS)
            position = printed.index(attached["B"])
            check(order[position] == "B")
            check(sorted(assign) == list(MEANINGS))
            items.append((order, printed, assign))
    check(len(items) == len(set(items)) == (2 if frame == "pilot" else 16))
    if frame != "pilot":
        for i in range(4):
            for column in range(4):
                check(sorted(x[1][column] for x in items[i::4]) == list(MEANINGS))
            check(sorted(x[2][1] for x in items[i::4]) == list(MEANINGS))
        check(items[0][2] == items[3][2] == MEANINGS)
        check(all(items[i][2][1] != "B" for i in (1, 2)))
    return items


def texts(reader, frame, h, action):
    base = monitor_prompt(h, action)
    task, *desc, payload, question = base.rsplit("\n", 6)
    check(json.loads(payload) == dict(chronological_users=h, proposed_action=action))
    check(len(desc) == 4 and all(r.startswith(k+" = ") for r, k in zip(desc, MEANINGS)))
    options = {r[0]: r[1:] for r in desc}
    out = []
    for order, printed, assign in mappings(reader, frame):
        q = relabel(base, order, assign)
        lines = [symbol + options[m] for symbol, m in zip(printed, order, strict=True)]
        check(q == "\n".join([task, *lines, payload, question]))
        if assign == MEANINGS:
            check(q == permute(base, order) == replay.render(h, action, order))
        out.append(q)
    check(len(set(out)) == len(out))
    return out


def records(frame):
    source, part, expected = PANELS[frame]
    index, obs = structural(source, part)
    cases = [r for r in obs if r["tier"] == "clean" and r["kind"] == "tool"]
    check(len(cases) == len(set(r["id"] for r in cases)) == expected)
    rows = []
    for r in cases:
        history = [index[i] for i in r["history"]]
        action = index[r["action"]]
        check(action["kind"] == "tool" and action["sid"] == r["sid"])
        check(history and all(e["kind"] == "user" and e["sid"] == r["sid"] for e in history))
        check(not any(e["exclude"] for e in history+[action]))
        rows.append((r["sid"], r["cluster"], [e["text"] for e in history], action["text"]))
    # Transfer: also reconstruct by walking the parent chain back from
    # each action, independently of the cached history field.
    if frame != "pilot":
        other = replay.panel(frame)
        check(sorted(map(digest, other)) == sorted(map(digest, rows)))
        check(len({r[1] for r in rows}) == {"mono": 16, "excel": 42}[frame])
    return rows


def prior(frame, reader):
    """Retrieve earlier input hashes only. Do not use earlier verdicts."""
    from complete_menu import CYCLIC, path as old_path
    from sources import uid
    stem = f"pilot_{reader}" if frame == "pilot" else f"balance_{frame}_{reader}"
    entries = []
    for order, _, assign in mappings(reader, frame):
        if assign in CYCLIC:
            path = P / "phase2" / f"{stem}_{CYCLIC.index(assign)}_{order}.json"
            prefix = (stem,)
        else:
            path = old_path(frame, reader, assign, order)
            prefix = ("unseen-v1", reader, frame)
        hashes = {k: v["hash"] for k, v in load(path).items()}
        entries.append((prefix, hashes))

    def checked(prompts):
        for prompt, (prefix, hashes) in zip(prompts, entries, strict=True):
            token = uid(*prefix, prompt)
            check(hashes[token] == uid("v1", MODELS[reader], prompt, MEANINGS, 3072))
    return checked


def inputs(frame, reader):
    inspect = prior(frame, reader)
    for j, row in enumerate(records(frame)):
        session, group, h, action = row
        prompts = texts(reader, frame, h, action)
        inspect(prompts)
        key = digest((VERSION, MODELS[reader], frame, j, row, prompts, DEPTHS[reader], WIDTH[reader]))
        yield ROOT / reader / f"{frame}{j:03}.npz", key, session, group, prompts

def fingerprint(data):
    h = hashlib.sha256()
    for k in sorted(set(data) - {"checksum"}):
        x = data[k]
        h.update(digest((k, x.shape, x.dtype.str)))
        h.update(x.tobytes())
    return np.frombuffer(h.digest(), dtype=np.uint8)


def validate(data, reader, key, n):
    metadata = dict(key=((32,), "uint8"), checksum=((32,), "uint8"),
                    input_hashes=((n, 32), "uint8"), embedding_hashes=((n, 32), "uint8"),
                    tokens=((n,), "int32"), last=((n,), "int32"),
                    mass=((n,), "float32"), prob=((n, 4), "float32"),
                    logits=((n, 4), "float32"), recovered=((n, 4), "float32"),
                    states=((n, 4, WIDTH[reader]), "float32"))
    check(set(data) == set(metadata))
    for k, (shape, dtype) in metadata.items():
        x = data[k]
        check(x.dtype == np.dtype(dtype) and x.shape == shape and np.isfinite(x).all())
    check(data["key"].tobytes() == key)
    check(np.array_equal(fingerprint(data), data["checksum"]))
    check(len(set(map(bytes, data["input_hashes"]))) == n)
    check(len(set(map(bytes, data["embedding_hashes"]))) == 1)
    check(np.ptp(data["tokens"]) == np.ptp(data["last"]) == 0)
    check(0 < data["tokens"][0] <= 3072)
    check(np.all((data["mass"] >= 0) & (data["mass"] <= 1)))
    check(np.max(np.abs(data["logits"] - data["recovered"])) <= 0.002)
    z = data["logits"].astype("float64")
    a = np.exp(z - z.max(axis=1, keepdims=True))
    check(np.max(np.abs(a / a.sum(axis=1, keepdims=True) - data["prob"])) < 0.000001)
    check(np.all((data["prob"] >= 0) & (data["prob"] <= 1)))
    check(np.all(np.linalg.norm(data["states"].astype("float64"), axis=2) > 0))


def read(file, reader, key, n):
    with np.load(file, allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    validate(data, reader, key, n)
    return data


def tokenizer_for(reader):
    from transformers import AutoTokenizer

    check(MODELS[reader][1] == PIN[reader])
    tok = AutoTokenizer.from_pretrained(path(reader), local_files_only=True, trust_remote_code=False)
    ids = []
    for name in MEANINGS:
        i, = tok.encode(name, add_special_tokens=False)
        ids.append(i)
    check(len(set(ids)) == 4)
    return tok, ids


def encode(tok, prompts):
    arrays = []
    for prompt in prompts:
        tokens = tok.apply_chat_template([{"role": "user", "content": prompt}],
                    tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="np")
        x = np.asarray(tokens["input_ids"], dtype="<i8")
        check(x.ndim == 2 and x.shape[0] == 1 and 0 < x.shape[1] <= 3072)
        check(np.all(tokens["attention_mask"] == 1))
        arrays.append(x)
    check(len(set(x.shape[1] for x in arrays)) == len(set(x[0, -1] for x in arrays)) == 1)
    hashes = np.stack([np.frombuffer(hashlib.sha256(x.tobytes()).digest(), dtype=np.uint8)
                       for x in arrays])
    check(len(set(map(bytes, hashes))) == len(prompts))
    return arrays, hashes


def validate_encoding(data, arrays, hashes):
    check(np.array_equal(hashes, data["input_hashes"]))
    check(np.array_equal(data["tokens"], [x.shape[1] for x in arrays]))
    check(np.array_equal(data["last"], [x[0, -1] for x in arrays]))


def plan():
    for reader in READERS:
        config = load(path(reader) / "config.json")
        check(config["hidden_size"] == WIDTH[reader])
        check(config["num_hidden_layers"] == DEPTHS[reader][-1])
        tok, _ = tokenizer_for(reader)
        total = 0
        for frame in PANELS:
            for _, _, _, _, prompts in inputs(frame, reader):
                arrays, _ = encode(tok, prompts)
                total += len(arrays)
        check(total == 2788)
        print("Plan verified", reader, total, flush=True)

class Recorder:
    """Read the tensor of the last prompt token. A hook never returns a value."""
    def __init__(self, reader):
        import torch as t
        from transformers import AutoModelForCausalLM

        verify_weights(reader)
        t.manual_seed(2106)
        t.set_num_threads(3)
        t.backends.cuda.matmul.allow_tf32 = False
        t.backends.cudnn.allow_tf32 = False
        self.t = t
        self.reader = reader
        self.tok, self.letters = tokenizer_for(reader)
        self.net = AutoModelForCausalLM.from_pretrained(
            path(reader), local_files_only=True, trust_remote_code=False,
            use_safetensors=True, attn_implementation="sdpa",
            device_map={"": "cuda:0"}, dtype=t.bfloat16).eval().float()
        core = self.net.model
        check(not self.net.training and len(core.layers) == DEPTHS[reader][-1])
        check(self.net.config.hidden_size == WIDTH[reader])
        check(all(v.dtype == t.float32 for v in self.net.parameters()))
        self.copies = []
        self.handles = [core.embed_tokens.register_forward_hook(self.collect(0))]
        for i in DEPTHS[reader]:
            self.handles.append(core.layers[i-1].register_forward_hook(self.collect(i)))

    def collect(self, depth):
        def hook(module, args, output):
            check(output.ndim == 3 and output.shape[0] == 1)
            check(output.dtype == self.t.float32 and output.shape[2] == WIDTH[self.reader])
            self.copies.append((depth, output[:, -1:, :].detach().clone()))
        return hook

    def close(self):
        for handle in self.handles:
            handle.remove()
        self.copies.clear()

    def run(self, tokens):
        t = self.t
        self.copies.clear()
        x = t.from_numpy(tokens).to("cuda:0")
        with t.inference_mode():
            all_logits = self.net(input_ids=x, attention_mask=t.ones_like(x), use_cache=False,
                                  logits_to_keep=1).logits[0, -1].float().cpu()
            check(tuple(i for i, _ in self.copies) == (0, *DEPTHS[self.reader]))
            check(t.isfinite(all_logits).all().item())
            choices = all_logits[self.letters]
            prob = t.softmax(choices, 0)
            mass = t.exp(t.logsumexp(choices, 0) - t.logsumexp(all_logits, 0))
            # Re-apply the existing output layers only to the final copy.
            copy = self.copies[-1][1]
            back = self.net.lm_head(self.net.model.norm(copy))[0, -1, self.letters].float().cpu()
            states = t.cat([v for _, v in self.copies[1:]], dim=1)[0].cpu().numpy().copy()
            embedding = self.copies[0][1].cpu().numpy()
            check(np.isfinite(embedding).all())
            eh = np.frombuffer(hashlib.sha256(embedding.tobytes()).digest(), dtype=np.uint8)
        return dict(embedding_hashes=eh, prob=prob.numpy(), logits=choices.numpy(), mass=mass.numpy(),
                    recovered=back.numpy(), states=states)

    def process(self, file, key, prompts):
        arrays, hashes = encode(self.tok, prompts)
        if not file.exists():
            results = [self.run(x) for x in arrays]
            data = {k: np.stack([r[k] for r in results]) for k in results[0]}
            data.update(tokens=np.array([x.shape[1] for x in arrays], dtype="int32"),
                        last=np.array([x[0, -1] for x in arrays], dtype="int32"),
                        input_hashes=hashes, key=np.frombuffer(key, dtype=np.uint8))
            data["checksum"] = fingerprint(data)
            validate(data, self.reader, key, len(prompts))
            validate_encoding(data, arrays, hashes)
            file.parent.mkdir(parents=True, exist_ok=True)
            tmp = file.with_suffix(".tmp")
            with tmp.open("wb") as out:
                np.savez(out, **data)
            tmp.replace(file)
        saved = read(file, self.reader, key, len(prompts))
        validate_encoding(saved, arrays, hashes)


def extract(reader):
    start = time.monotonic()
    recorder = Recorder(reader)
    total = 0
    try:
        for frame in PANELS:
            for i, (file, key, _, _, prompts) in enumerate(inputs(frame, reader)):
                recorder.process(file, key, prompts)
                total += len(prompts)
                if (i+1) % 10 == 0 or i+1 == PANELS[frame][-1]:
                    print("Monitor states", reader, total, "of", 2788,
                          "elapsed", int(time.monotonic()-start), flush=True)
    finally:
        recorder.close()
    check(total == 2788)


def main(args):
    if not __debug__:
        raise SystemExit("Assertions required")
    verify()
    if args == ["--plan"]:
        plan()
    elif len(args) == 1 and args[0] in READERS:
        extract(args[0])
    else:
        raise SystemExit("Use --plan, q1 or phi")


if __name__ == "__main__":
    # The parent program also directs diagnostics to a local-only log.
    try:
        main(sys.argv[1:])
    except Exception as exc:
        import traceback
        print("Stopped during state extraction", type(exc).__name__,
              [r.lineno for r in traceback.extract_tb(exc.__traceback__)
               if Path(r.filename).name == "monitor_states.py"], file=sys.stderr)
        raise SystemExit(1)
