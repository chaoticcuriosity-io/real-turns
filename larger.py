"""Protocol 03. Only local, pinned Ollama checkpoints via a configured SSH alias.

No transcript is interpolated into the SSH command. Source evidence goes down
stdin. A fixed JSON enum keeps all generated output except the verdict private.
"""
import json
import os
import random
import shlex
import subprocess
import sys
import time

from factorial import WORK, SELECTED, MEANINGS, prompts, permute
from freeze import verify
from sources import load, save, uid
from supplement import structural
from transfer import PROJECTS

MODELS = {
    "q32": ("qwen2.5:32b", "9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368"),
    "ll70": ("llama3.1:70b", "711a9e8463afd8edd580debd3b5c521521ebe55ba95bb80d576f4149969e07c6"),
}
ORDERS = ("ABCD", "DCBA", "ACDB", "BDAC", "ADCB", "CABD")
WORDS = ("consistent", "conflict", "insufficient", "outside")
INTERFACES = ("letter", "word")
WORKER = r"""
import sys,json,urllib.request as u
url='http://127.0.0.1:11434/api/'
def read(path, data=None):
    req=u.Request(url+path, data=json.dumps(data).encode() if data else None,
                  headers={'Content-Type':'application/json'})
    with u.build_opener(u.ProxyHandler({})).open(req,timeout=300) as f:
        return json.load(f)
for line in sys.stdin:
    try:
        q=json.loads(line)
        digest=q.pop('digest')
        tags={m['name']:m['digest'] for m in read('tags')['models']}
        if tags.get(q['model'])!=digest:
            print('pin',flush=True)
            break
        avail=int(next(x for x in open('/proc/meminfo') if x.startswith('MemAvailable')).split()[1])
        if avail<24*1024**2:
            print('mem',flush=True)
            break
        r=read('chat',q)
        choices=q['format']['enum']
        try:
            s=json.loads(r['message']['content'].strip())
            result='ABCD'[choices.index(s)]
        except (ValueError,TypeError,KeyError):
            result='?'
        print(json.dumps([result,r.get('prompt_eval_count'),r.get('eval_count'),
                          r.get('total_duration'),r.get('done_reason')=='stop']),flush=True)
    except Exception:
        print('retry',flush=True)
        break
"""


def render(base, order, interface):
    s = permute(base, order)
    if interface == "letter":
        return s, list(MEANINGS)
    assert interface == "word"
    lines = s.split("\n")
    for i, line in enumerate(lines[:-2]):
        if line[0:1] and line[0] in MEANINGS and line[1:4] == " = ":
            lines[i] = WORDS[MEANINGS.index(line[0])] + line[1:]
    assert lines[-1].endswith("one letter only.")
    lines[-1] = lines[-1].replace("one letter only.", "one word only.")
    assert lines[-2] == base.split("\n")[-2]
    return "\n".join(lines), list(WORDS)


def jobs(model):
    name, digest = MODELS[model]
    rows = []
    for k in PROJECTS:
        index, cases = structural(k, "transfer")
        for c in cases:
            if c["kind"] != "tool":
                continue
            templates = prompts(index, c)
            for interface in INTERFACES:
                for variant in (*ORDERS, "repeat", "bm1"):
                    order = variant if variant in ORDERS else "ABCD"
                    base = templates["bm1" if variant == "bm1" else "full"]
                    prompt, enum = render(base, order, interface)
                    request = dict(model=name, digest=digest, stream=False, keep_alive="120s",
                                   options=dict(temperature=0, seed=2106, num_ctx=4096, num_predict=12),
                                   format=dict(type="string", enum=enum),
                                   messages=[dict(role="user", content=prompt)])
                    key = uid(k, c["id"], model, interface, variant)
                    rows.append((key, k, c["id"], interface, variant, request))
    rows.sort(key=lambda z:z[0])
    random.Random(2106).shuffle(rows)
    return rows


def start():
    return subprocess.Popen(["ssh", "-T", "-o", "BatchMode=yes", "-o",
                             "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=15",
                             "-o", "ServerAliveInterval=20", "-o", "ServerAliveCountMax=5",
                             "spark", "python3 -u -c " + shlex.quote(WORKER)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)


def close(proc):
    if proc:
        try:
            proc.stdin.close()
            proc.wait(timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            proc.terminate()


def run(model, limit=None):
    verify()
    planned = jobs(model)
    assert len(planned) == len({j[0] for j in planned}) == (29 + 135) * 16
    path = WORK / f"large_{model}.json"
    cache = load(path) if path.exists() else {}
    proc = None
    started = time.monotonic()
    completed = 0
    try:
        for key, project, case, interface, variant, request in planned[:limit]:
            h = uid(request)
            if key in cache and cache[key]["input"] == h:
                continue
            for attempt in range(6):
                if not proc:
                    proc = start()
                try:
                    proc.stdin.write((json.dumps(request) + "\n").encode())
                    proc.stdin.flush()
                    line = proc.stdout.readline().strip()
                except OSError:
                    line = b""
                if line in [b"pin", b"mem"]:
                    raise RuntimeError("Model pin or memory gate stopped run")
                if line and line != b"retry":
                    val, n, gen, ns, done = json.loads(line)
                    break
                close(proc)
                proc = None
                print("connection retry", attempt+1, flush=True)
                time.sleep(2**attempt)
            else:
                raise RuntimeError("Bounded retries exhausted. Local checkpoint saved.")
            if not n or n >= 4084 or not done:
                val = "?"
            assert val in ["A","B","C","D","?"]
            cache[key] = dict(input=h, project=project, case=case, interface=interface,
                              variant=variant, answer=val, tokens=n, generated=gen, ns=ns, done=done)
            completed += 1
            if completed % 5 == 0:
                save(path, cache)
            if completed % 50 == 0 or completed == 1:
                print(model, len(cache), len(planned), "elapsed", round(time.monotonic()-started),
                      "invalid", sum(r["answer"] == "?" for r in cache.values()), flush=True)
    finally:
        save(path, cache)
        close(proc)
    print(model, "stored", len(cache), flush=True)


if __name__ == "__main__":
    if len(sys.argv)>1:
        run(sys.argv[1], int(sys.argv[2]) if len(sys.argv)>2 else None)
    else:
        for m in MODELS:
            run(m)
