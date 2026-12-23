"""Run the public HumanEval+ tests from Hugging Face. Kept apart from core-v2.

The pinned file is downloaded on request and never committed. Its Python is read
as data. Model answers and reference code run only in the Docker sandbox.
"""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit
from urllib.request import urlopen

from . import baseline, bench

ROOT = Path(__file__).resolve().parents[1]
SUITE = "humanevalplus"
DATASET = "evalplus/humanevalplus"
REVISION = "d32357cf319e50e9c8d8dab5ea876c72b0fd321b"
SHA256 = "908377f1daf28dcb36846db73a5662b2e05a9907407c2696c89ad9d3b0b04492"
SIZE = 11452868
URL = f"https://huggingface.co/datasets/{DATASET}/resolve/{REVISION}/test.jsonl"
CACHE = ROOT / "runs/open-tests/humanevalplus.jsonl"
CASES = 125033
IDS = [f"HumanEval/{n}" for n in range(164)]
MAX_TOKENS = 16384
SKIPPED_ROOTS = (275, 283, 714, 792)  # HumanEval/32
PREFIX = ("Return Python 3.12 source only, using the standard library. Complete the function "
          "below. Return the whole self-contained program with its imports and any helper "
          "functions. No I/O, files, network or prose.\n\n")


# The next functions also run inside the container, so they must stay self-contained.
def pack(x):
    """JSON with tags for the Python types that JSON would lose."""
    if x is None or isinstance(x, (bool, str)):
        return x
    if isinstance(x, int):
        return x if abs(x) < 2**53 else {"i": hex(x)}
    if isinstance(x, float):
        return x if x - x == 0 else {"f": repr(x)}
    if isinstance(x, list):
        return [pack(v) for v in x]
    if isinstance(x, tuple):
        return {"t": [pack(v) for v in x]}
    if isinstance(x, (set, frozenset)):
        return {"s": [pack(v) for v in x]}
    if isinstance(x, dict):
        return {"d": [[pack(k), pack(v)] for k, v in x.items()]}
    raise TypeError("Unsupported value")


def unpack(x):
    if isinstance(x, list):
        return [unpack(v) for v in x]
    if not isinstance(x, dict):
        return x
    (tag, v), = x.items()
    if tag == "i":
        return int(v, 16)
    if tag == "f":
        return float(v)
    if tag == "d":
        return {unpack(k): unpack(w) for k, w in v}
    return {"t": tuple, "s": set}[tag](unpack(w) for w in v)


def floats(x):
    return isinstance(x, float) or isinstance(x, (list, tuple)) and all(isinstance(v, float) for v in x)


def close(out, exp, tol):
    if isinstance(exp, (list, tuple)):
        return (isinstance(out, (list, tuple)) and len(out) == len(exp)
                and all(close(a, b, tol) for a, b in zip(out, exp)))
    if not all(isinstance(v, (int, float)) for v in (out, exp)):
        return False
    if out == exp or (out != out and exp != exp):
        return True
    try:
        gap = abs(out - exp)
        return gap - gap == 0 and gap <= tol + 1e-7 * abs(exp)
    except OverflowError:
        return False


def same(out, exp, tol):
    """The upstream rule: exact equality, or a small tolerance for float answers."""
    if out == exp:
        return True
    tol = tol or (1e-6 if floats(exp) else 0)
    return bool(tol) and close(out, exp, tol)


WRAPPER = "import json,sys\n" + "\n".join(
    inspect.getsource(f) for f in (pack, unpack, floats, close, same)) + """
code,job=json.load(sys.stdin)
out,sys.stdout=sys.stdout,open('/dev/null','w')
def program(source,name):
    ns={'__name__':name}
    exec(compile(source,name,'exec'),ns)
    return ns
f=program(code,'solution')[job['entry']]
if job['oracle']:
    g=program(job['oracle'],'oracle')['ref_func']
    result=[bool(same(f(*unpack(x)),g(*unpack(x)),job['tol'])) for x in job['inputs']]
else:
    result=[pack(f(*unpack(x))) for x in job['inputs']]
json.dump(result,out,allow_nan=False)
"""


def fetch(path=CACHE):
    """Download once. Only the exact reviewed bytes are ever used."""
    if not path.exists():
        with urlopen(URL, timeout=60) as response:
            data = response.read(SIZE + 1)
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError("Download does not match the pinned file")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Local copy does not match the pinned file. Delete it and fetch again")
    return data.decode("utf-8")


def parse(row):
    """Read inputs and answers as literals. Never execute the downloaded test on the host."""
    tree = ast.parse(row["test"])
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    check = functions["check"]
    values = {n.targets[0].id: ast.literal_eval(n.value) for n in check.body if isinstance(n, ast.Assign)}
    task = dict(id=row["task_id"], entry=row["entry_point"], prompt=row["prompt"], prefix=PREFIX,
                reference=row["prompt"] + row["canonical_solution"], inputs=values["inputs"],
                results=values.get("results"), rule="equal", tol=0, oracle=None)
    call = check.body[-1].body[-1]
    if "_poly" in functions:
        # Upstream unpacks the answer instead of the input here, so no answer can pass as published.
        # The published reference also misses the root on the skipped inputs.
        task.update(rule="root", results=None,
                    inputs=[x for i, x in enumerate(task["inputs"]) if i not in SKIPPED_ROOTS])
    else:
        task["tol"] = ast.literal_eval(call.value.args[2])
    if "ref_func" in functions:
        # Some of these answers have millions of digits or items. Compare inside the container.
        task.update(rule="oracle", oracle="from typing import *\nimport math\n"
                    + ast.unparse(functions["ref_func"]))
    elif task["rule"] == "equal" and len(task["results"]) != len(task["inputs"]):
        raise ValueError("Incomplete answers")
    return task


def load_tasks():
    tasks = [parse(json.loads(line)) for line in fetch().splitlines()]
    if [t["id"] for t in tasks] != IDS:
        raise ValueError("Unexpected task list")
    if sum(len(t["inputs"]) for t in tasks) != CASES:
        raise ValueError("Unexpected case count")
    return tasks


def protocol(max_tokens=MAX_TOKENS):
    p = dict(version="open-tests-v1", suite=SUITE, dataset=DATASET, revision=REVISION,
             dataset_sha256=SHA256, image=bench.IMAGE, max_tokens=max_tokens,
             extraction="single-python-fence-v1")
    return dict(p, digest=hashlib.sha256(bench.canonical([p, PREFIX, WRAPPER, SKIPPED_ROOTS]).encode()).hexdigest())


def root(xs, x):
    """Is x a zero of the polynomial xs, allowing for rounding in large terms?"""
    if not isinstance(x, (int, float)) or x - x != 0:
        return False
    terms = [c * x**i for i, c in enumerate(xs)]
    return abs(sum(terms)) <= 1e-4 + 1e-12 * max(map(abs, terms))


def grade(task, code):
    if not isinstance(code, str) or not code.strip() or len(code) > 64000:
        return "invalid_submission"
    job = dict(entry=task["entry"], oracle=task["oracle"], tol=task["tol"],
               inputs=[pack(x) for x in task["inputs"]])
    status, output = bench.sandbox(code, job, WRAPPER, limit=16 * 1024 * 1024,
                                   memory="768m", cpu=30, timeout=60)
    if status != "ok":
        return status
    if not isinstance(output, list) or len(output) != len(task["inputs"]):
        return "invalid_output"
    try:
        if task["rule"] == "oracle":
            good = all(x is True for x in output)
        elif task["rule"] == "root":
            good = all(root(xs, x) for x, (xs,) in zip(map(unpack, output), task["inputs"]))
        else:
            good = all(same(unpack(x), exp, task["tol"]) for x, exp in zip(output, task["results"]))
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return "invalid_output"
    return "pass" if good else "wrong"


def grade_all(tasks, answers, jobs=3):
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(grade, tasks, answers))


def preflight(tasks):
    subprocess.run(["docker", "image", "inspect", bench.IMAGE], check=True, stdout=subprocess.DEVNULL)
    failed = [t["id"] for t, s in zip(tasks, grade_all(tasks, [t["reference"] for t in tasks])) if s != "pass"]
    if failed:
        raise RuntimeError("Reference failed for " + ", ".join(failed))


def wrong_answers_rejected(tasks):
    stubs = [f"def {t['entry']}(*args): return None" for t in tasks]
    return all(s != "pass" for s in grade_all(tasks, stubs))


def harness():
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    return git("rev-parse", "HEAD"), not git("status", "--porcelain")


def check_base(base):
    url = urlsplit(base)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.query or url.fragment):
        raise ValueError("Use a bare HTTP(S) API base")
    if os.getenv("LAB_API_KEY") and url.scheme != "https" and url.hostname not in (
            "localhost", "127.0.0.1", "::1"):
        raise ValueError("Use HTTPS or loopback with credentials")


def run(tasks, args):
    check_base(args.base_url)
    commit, clean = harness()
    args.out.mkdir(parents=True, exist_ok=False)
    preflight(tasks)
    utc, wall, answers = baseline.measure(tasks, args)
    proto = protocol()
    picked = [(None, "truncated") if stats["finish"] in ("length", "max_tokens") else bench.extract(code)
              for code, stats in answers]
    outcomes = ["truncated" if fmt == "truncated" else "" for _, fmt in picked]
    todo = [i for i, o in enumerate(outcomes) if not o]
    for i, outcome in zip(todo, grade_all([tasks[i] for i in todo], [picked[i][0] for i in todo])):
        outcomes[i] = outcome
    rows = [dict(task=t["id"], model=args.model, protocol=proto["digest"], outcome=o, passed=o == "pass",
                 format=fmt, **stats) for t, o, (_, fmt), (_, stats) in zip(tasks, outcomes, picked, answers)]
    meta = dict(proto, author=args.author, utc=utc, candidate=args.model, task_count=len(tasks),
                workers=args.workers, inference_wall_seconds=wall, harness_commit=commit, harness_clean=clean,
                reasoning=os.getenv("LAB_REASONING_EFFORT") or "default")
    (args.out / "candidate.jsonl").write_text("".join(bench.canonical(r) + "\n" for r in rows))
    (args.out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(sum(r["passed"] for r in rows), "of", len(rows), "HumanEval+ tasks passed")
    if not clean:
        print("Note: this clone has uncommitted changes. Describe them in the report README.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["check", "verify", "run"])
    p.add_argument("--base-url")
    p.add_argument("--model")
    p.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    p.add_argument("--author", type=bench.public_author, help="Public GitHub handle for shared results")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    args.max_tokens = MAX_TOKENS
    try:
        tasks = load_tasks()
        print(len(tasks), "HumanEval+ tasks;", CASES, "cases;", protocol()["digest"])
        if args.action == "verify":
            preflight(tasks)
            if not wrong_answers_rejected(tasks):
                raise RuntimeError("Known wrong solution was not rejected")
            print("All references passed. Every wrong control was rejected.")
        if args.action == "run":
            if not (args.base_url and args.model and args.out):
                p.error("run needs --base-url, --model and --out")
            run(tasks, args)
    except (ValueError, OSError, RuntimeError, KeyError, subprocess.SubprocessError) as err:
        sys.exit(str(err))


if __name__ == "__main__":
    main()
