"""Compare a local model with Opus 5.5 on a public suite, using your Claude Code login instead of an API key.

Claude Code adds its own text to every prompt, so this is close to an API comparison but not identical.
Record "opus_via" in credit.json when you publish a run. Uses your Claude plan's allowance.
"""
import argparse
import json
import os
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import baseline, bench, compare

FLAGS = ["-p", "--model", bench.OPUS, "--effort", "medium", "--system-prompt", "", "--tools", "",
         "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
         "--disable-slash-commands", "--output-format", "stream-json", "--verbose"]


def read(lines):
    """Return the first reply. Claude Code continues after the output limit, so stop there and mark it cut off."""
    text, models = [], set()
    for line in lines:
        event = json.loads(line)
        kind = event["type"]
        if kind == "assistant":
            models.add(event["message"]["model"])
            text += [b["text"] for b in event["message"]["content"] if b["type"] == "text"]
        elif kind == "user" or (kind == "result" and "output token maximum" in str(event.get("result"))):
            if "utput token" not in json.dumps(event) or models - {bench.OPUS, "<synthetic>"}:
                raise RuntimeError("Unexpected turn or model")
            return "\n".join(text), {"returned_model": bench.OPUS, "finish": "max_tokens",
                                     "input_tokens": None, "output_tokens": None}
        elif kind == "result":
            if event["is_error"] or models != {bench.OPUS} or set(event["modelUsage"]) != {bench.OPUS}:
                raise RuntimeError("Error reply or unexpected model")
            used = event["usage"]
            sent = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
            return "\n".join(text), {"returned_model": bench.OPUS, "finish": event["stop_reason"],
                                     "input_tokens": sum(used.get(k) or 0 for k in sent),
                                     "output_tokens": used.get("output_tokens")}
    raise RuntimeError("No complete reply")


def ask(task, claude, cap=16384):
    """One fresh session in an empty folder, with no tools, settings or project files."""
    env = {k: os.environ[k] for k in ("HOME", "USER", "PATH") if k in os.environ}
    env.update(TERM="dumb", CLAUDE_CODE_MAX_OUTPUT_TOKENS=str(cap))
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as empty:
        process = subprocess.Popen([claude, *FLAGS], cwd=empty, env=env, text=True, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        timer = threading.Timer(900, process.kill)
        timer.start()
        try:
            process.stdin.write(task.get("prefix", bench.PREFIX) + task["prompt"])
            process.stdin.close()
            code, stats = read(process.stdout)
        except (RuntimeError, OSError, ValueError, KeyError) as e:
            raise RuntimeError(f"Opus failed on {task['id']} ({e}). Incomplete run. No score.") from None
        finally:
            timer.cancel()
            process.kill()
            process.wait()
            process.stdout.close()
    return code, dict(stats, seconds=round(time.monotonic() - start, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--author", type=bench.public_author, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--suite", type=Path, default=bench.CURRENT)
    parser.add_argument("--claude", default="claude", help="Path to a Claude Code version that supports Opus 5.5")
    args = parser.parse_args()
    args.workers, args.max_tokens = 4, bench.standard_cap(args.suite.name)
    if os.getenv("LAB_REASONING_EFFORT"):
        parser.error("Unset LAB_REASONING_EFFORT for a paired run")
    if args.out.exists():
        parser.error("Use a new output directory")
    tasks = bench.public_tasks(args.suite)
    protocol = bench.make_protocol(tasks, args.suite.name, args.max_tokens)
    bench.preflight(tasks)
    utc = datetime.now(timezone.utc).isoformat()

    def opus():
        with ThreadPoolExecutor(args.workers) as pool:
            return list(pool.map(lambda task: ask(task, args.claude, args.max_tokens), tasks))

    with ThreadPoolExecutor(2) as pool:
        local, reference = pool.submit(baseline.measure, tasks, args), pool.submit(opus)
        answers = {"candidate": local.result()[2], "opus": reference.result()}

    def grade(item):
        arm, task, (code, stats) = item
        outcome, audit = bench.evaluate(task, code, stats["finish"], protocol)
        return arm, dict(task=task["id"], family=task["family"], track=task["track"],
                         model=bench.OPUS if arm == "opus" else args.model, protocol=protocol["digest"],
                         passed=outcome == "pass", outcome=outcome, **audit, **stats)

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(grade, [(arm, t, a) for arm in answers for t, a in zip(tasks, answers[arm])]))
    args.out.mkdir(parents=True)
    for arm in answers:
        (args.out / f"{arm}.jsonl").write_text("".join(bench.canonical(r) + "\n" for a, r in rows if a == arm))
    meta = dict(protocol, author=args.author, utc=utc, candidate=args.model, reference=bench.OPUS,
                task_count=len(tasks))
    (args.out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    result = compare.compare(compare.load(args.out / "opus.jsonl"), compare.load(args.out / "candidate.jsonl"))
    (args.out / "report.json").write_text(json.dumps({**meta, "comparison": result}, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
