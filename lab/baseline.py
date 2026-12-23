"""One candidate-only run of a versioned suite, using bounded parallel inference."""
import argparse
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import bench


def measure(tasks, args):
    def call(task):
        start = time.monotonic()
        code, stats = bench.request(task, "candidate", args)
        return code, dict(stats, seconds=round(time.monotonic() - start, 3))

    start_utc = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        answers = list(pool.map(call, tasks))
    wall = round(time.monotonic() - start, 3)
    if len({stats["returned_model"] for _, stats in answers}) != 1:
        raise ValueError("Returned model changed. No score.")
    return start_utc, wall, answers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--suite", type=Path, default=bench.CURRENT)
    parser.add_argument("--author", type=bench.public_author, help="Public GitHub handle for shared results")
    args = parser.parse_args()
    args.max_tokens = bench.standard_cap(args.suite.name)
    url = urlsplit(args.base_url)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.query or url.fragment):
        parser.error("Use a bare HTTP(S) API base")
    if os.getenv("LAB_API_KEY") and url.scheme != "https" and url.hostname not in (
            "localhost", "127.0.0.1", "::1"):
        parser.error("Use HTTPS or loopback with credentials")
    tasks = bench.public_tasks(args.suite)
    protocol = bench.make_protocol(tasks, args.suite.name, args.max_tokens)
    args.out.mkdir(parents=True, exist_ok=False)
    bench.preflight(tasks)
    utc, wall, answers = measure(tasks, args)
    rows = []
    for task, (code, stats) in zip(tasks, answers):
        outcome, audit = bench.evaluate(task, code, stats["finish"], protocol)
        digest = hashlib.sha256(code.encode()).hexdigest() if isinstance(code, str) else None
        row = dict(task=task["id"], track=task["track"], family=task["family"],
                   protocol=protocol["digest"], model=args.model, outcome=outcome,
                   passed=outcome == "pass", answer_sha256=digest,
                   cases=len(task["cases"]), **audit, **stats)
        rows.append(row)
        print(task["id"], outcome, stats["seconds"], flush=True)
    meta = dict(protocol, author=args.author, utc=utc, candidate=args.model, reference=None, task_count=len(tasks),
                workers=args.workers, inference_wall_seconds=wall)
    (args.out / "candidate.jsonl").write_text("".join(bench.canonical(r)+"\n" for r in rows))
    (args.out / "run.json").write_text(json.dumps(meta, indent=2)+"\n")
    print(sum(r["passed"] for r in rows), "of", len(rows), "tasks passed")


if __name__ == "__main__":
    main()
