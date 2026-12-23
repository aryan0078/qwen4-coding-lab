"""Public function-generation benchmark. No model code runs in the host Python."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from .compare import TRACKS, compare, load
from .smoke import NoRedirect

OPUS = "claude-opus-5-5"
IMAGE = "python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
SUITE = Path(__file__).resolve().parents[1] / "benchmarks/core-v1"
CURRENT = SUITE.with_name("core-v2")
PREFIX = ("Return Python 3.12 source only. Implement solve(data) using the standard "
          "library. Accept one decoded JSON argument. Return a JSON value. No I/O, "
          "files, network, markdown or prose. Calls may repeat.\n\n")
WRAPPER = """import json,sys
code,inputs=json.load(sys.stdin)
ns={}
exec(compile(code,'solution','exec'),ns)
print(json.dumps([ns['solve'](x) for x in inputs],allow_nan=False))
"""
FIELDS = {"id", "track", "family", "author", "license", "origin", "prompt", "reference", "cases"}


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def public_tasks(folder):
    """Reject non-public inputs before processing or sending any prompts."""
    from .public_guard import check_content, check_path

    base = CURRENT.parent
    if (base.is_symlink() or folder.is_symlink() or folder.resolve().parent != base
            or not re.fullmatch(r"[a-z][a-z0-9-]*-v[1-9][0-9]*", folder.name)):
        raise ValueError("Only versioned public benchmarks inside benchmarks/ are allowed")
    for file in folder.iterdir():
        if file.is_symlink() or not file.is_file() or file.suffix != ".json" or file.stat().st_nlink != 1:
            raise ValueError("Unsupported public suite entry")
        check_path(folder.name + "/" + file.name, "100644")
        check_content(file.name, file.read_bytes())
    return validate(folder)


def validate(folder):
    tasks = []
    families = set()
    prompts = set()
    for path in sorted(folder.glob("*.json")):
        t = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(t, dict) or set(t) != FIELDS:
            raise ValueError(f"{path.name}: incorrect fields")
        if any(not isinstance(t[k], str) or not t[k].strip() for k in FIELDS - {"cases"}):
            raise ValueError(f"{path.name}: empty metadata")
        if (path.stem != t["id"] or t["track"] not in TRACKS
                or any(not re.fullmatch("[a-z][a-z0-9-]{1,63}", t[k]) for k in ("id", "family"))
                or t["license"] != "Apache-2.0" or len(t["prompt"]) > 4000
                or len(t["reference"]) > 16000):
            raise ValueError(f"{path.name}: invalid ID, track, license or size")
        cases = t["cases"]
        if (not isinstance(cases, list) or not 5 <= len(cases) <= 100
                or any(not isinstance(c, dict) or set(c) != {"input", "expected"} for c in cases)
                or len({canonical(c["input"]) for c in cases}) != len(cases)
                or len({canonical(c["expected"]) for c in cases}) < 2
                or len(canonical(cases)) > 32000):
            raise ValueError(f"{path.name}: invalid or duplicate test cases")
        if t["family"] in families or t["prompt"].strip() in prompts:
            raise ValueError("Use distinct families and prompts in this public suite")
        families.add(t["family"])
        prompts.add(t["prompt"].strip())
        tasks.append(t)
    counts = [sum(t["track"] == track for t in tasks) for track in TRACKS]
    if min(counts) < 2 or len(set(counts)) != 1:
        raise ValueError("Need equal track counts with at least two tasks each")
    return tasks


def sandbox(code, inputs, wrapper=WRAPPER, limit=65536, memory="192m", cpu=4, timeout=20):
    """One disposable process per task. No answer keys, mounts or env forwarding."""
    name = "qcl-" + uuid.uuid4().hex
    command = ["docker", "run", "--name", name, "--rm", "-i", "--pull=never",
               "--network=none", "--read-only", "--user=65534:65534", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--pids-limit=16", "--memory=" + memory,
               "--cpus=1", "--ulimit", f"cpu={cpu}:{cpu}", "--log-driver=none",
               IMAGE, "python", "-I", "-S", "-B", "-c", wrapper]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as proc:
        output = []

        def exchange():
            try:
                proc.stdin.write(canonical([code, inputs]).encode())
                proc.stdin.close()
                output.append(proc.stdout.read(limit + 1))
                proc.stdout.close()
            except (BrokenPipeError, OSError):
                return

        worker = threading.Thread(target=exchange, daemon=True)
        worker.start()
        try:
            rc = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
            return "timeout", None
        finally:
            worker.join(timeout=5)
        if rc in (125, 126, 127):
            raise RuntimeError("Docker failed. Check daemon, image and limits.")
        if rc or not output or len(output[0]) > limit:
            return "runtime_error", None
        try:
            return "ok", json.loads(output[0])
        except (ValueError, RecursionError):
            return "invalid_output", None


def grade(task, code):
    if not isinstance(code, str) or not code.strip() or len(code) > 64000:
        return "invalid_submission"
    status, actual = sandbox(code, [c["input"] for c in task["cases"]])
    if status != "ok":
        return status
    try:
        return "pass" if canonical(actual) == canonical([c["expected"] for c in task["cases"]]) else "wrong"
    except (ValueError, RecursionError):
        return "invalid_output"


def preflight(tasks):
    subprocess.run(["docker", "image", "inspect", IMAGE], check=True, stdout=subprocess.DEVNULL)
    for task in tasks:
        status = grade(task, task["reference"])
        if status != "pass":
            raise RuntimeError(f"Reference failed for {task['id']}: {status}")
    if grade(tasks[0], "def solve(data): return None") != "wrong":
        raise RuntimeError("Known wrong solution was not rejected")


def request(task, arm, args):
    opus = arm == "opus"
    model = OPUS if opus else args.model
    headers = {"Content-Type": "application/json"}
    if opus:
        url = "https://api.anthropic.com/v1/messages"
        headers.update({"x-api-key": os.environ["ANTHROPIC_API_KEY"],
                        "anthropic-version": "2023-06-01"})
    else:
        url = args.base_url.rstrip("/") + "/chat/completions"
        if os.getenv("LAB_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["LAB_API_KEY"]
    payload = {"model": model, "max_tokens": args.max_tokens,
               "messages": [{"role": "user", "content": task.get("prefix", PREFIX) + task["prompt"]}]}
    if os.getenv("LAB_REASONING_EFFORT"):  # Adam 2026-12-23: disclosed override, not a protocol change
        payload["thinking"] = True
        payload["reasoning_effort"] = os.environ["LAB_REASONING_EFFORT"]
    req = Request(url, canonical(payload).encode(), headers)
    with build_opener(NoRedirect()).open(req, timeout=1800) as response:
        result = json.load(response)
    returned = result.get("model")
    if not isinstance(returned, str) or not returned or (opus and returned != OPUS):
        raise ValueError("Unexpected or missing response model ID")
    usage = result.get("usage") or {}
    if opus:
        code = "\n".join(b["text"] for b in result["content"] if b["type"] == "text")
        finish = result.get("stop_reason")
    else:
        choice = result["choices"][0]
        code = choice["message"].get("content")
        finish = choice.get("finish_reason")
    stats = {"returned_model": returned, "finish": finish,
             "input_tokens": usage.get("input_tokens" if opus else "prompt_tokens"),
             "output_tokens": usage.get("output_tokens" if opus else "completion_tokens")}
    return code, stats


def public_author(value):
    handle = value.removeprefix("@")
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", handle) or "--" in handle:
        raise argparse.ArgumentTypeError("Supply a public GitHub handle")
    return "@" + handle


def extract(code):
    """Isolate exactly one complete Python block, without editing its contents."""
    if not isinstance(code, str) or len(code) > 64000 or not code.strip():
        return None, "invalid"
    lines = code.splitlines(keepends=True)
    markers = [(n, m[1], m[2].strip().lower()) for n, line in enumerate(lines)
               if (m := re.fullmatch(r"[ ]{0,3}(`{3,}|~{3,})(.*)", line.rstrip("\r\n")))]
    if not markers:
        return code, "raw"
    if len(markers) != 2:
        return None, "ambiguous"
    (start, opening, lang), (end, closing, tail) = markers
    if (lang not in ("", "python", "py", "python3") or tail
            or opening[0] != closing[0] or len(closing) < len(opening)):
        return None, "invalid"
    body = "".join(lines[start+1:end])
    if not body.strip():
        return None, "invalid"
    return body, "fenced"


def evaluate(task, code, finish, protocol):
    """One attempt, one candidate. A raw-format audit is never a second solution."""
    if finish in ("length", "max_tokens"):
        return "truncated", {"format": "truncated", "strict_outcome": "truncated"}
    if protocol.get("version") != "python-function-v2":
        return grade(task, code), {}
    source, fmt = extract(code)
    if source is None:
        return "invalid_submission", {"format": fmt, "strict_outcome": "invalid_submission"}
    status = grade(task, source)
    strict = grade(task, code) if fmt == "fenced" else status
    return status, {"format": fmt, "strict_outcome": strict}


def run(tasks, args, protocol):
    parsed = urlsplit(args.base_url)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment):
        raise ValueError("Supply an HTTP(S) API base without credentials, query or fragment")
    if os.getenv("LAB_API_KEY") and parsed.scheme != "https" and parsed.hostname not in (
            "localhost", "127.0.0.1", "::1"):
        raise ValueError("Use HTTPS or loopback with a local key")
    if args.with_opus and not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("Set ANTHROPIC_API_KEY for the paid comparison")
    directory = args.out
    if directory.exists():
        raise ValueError("Use a new output directory")
    preflight(tasks)
    directory.mkdir(parents=True)
    meta = dict(protocol, author=getattr(args, "author", None), utc=datetime.now(timezone.utc).isoformat(), candidate=args.model,
                reference=OPUS if args.with_opus else None, task_count=len(tasks))
    (directory / "run.json").write_text(json.dumps(meta, indent=2))
    ids = {}
    for i, task in enumerate(tasks):
        arms = ["candidate", "opus"] if args.with_opus else ["candidate"]
        for arm in (arms[::-1] if i % 2 else arms):
            start = time.monotonic()
            try:
                code, stats = request(task, arm, args)
            except (TimeoutError, OSError, KeyError, TypeError, ValueError, IndexError) as e:
                raise RuntimeError(f"{arm} API failure on {task['id']} ({type(e).__name__}, "
                                   f"{getattr(e,'code','no status')}). Incomplete run. No score.") from None
            elapsed = round(time.monotonic() - start, 3)
            if ids.setdefault(arm, stats["returned_model"]) != stats["returned_model"]:
                raise RuntimeError("Model changed mid-run. No score.")
            status, audit = evaluate(task, code, stats["finish"], protocol)
            row = dict(task=task["id"], family=task["family"], track=task["track"],
                       model=OPUS if arm == "opus" else args.model, protocol=protocol["digest"],
                       passed=status == "pass", outcome=status, seconds=elapsed, **audit, **stats)
            with (directory / (arm + ".jsonl")).open("a", encoding="utf-8") as f:
                print(canonical(row), file=f)
            print(task["id"], arm, status, flush=True)
    if args.with_opus:
        baseline, candidate = load(directory / "opus.jsonl"), load(directory / "candidate.jsonl")
        if set(baseline) != {t["id"] for t in tasks}:
            raise RuntimeError("Incomplete coverage")
        report = {**meta, "comparison": compare(baseline, candidate)}
        (directory / "report.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
    print("Saved", directory)


def standard_cap(name):
    """Output tokens allowed per answer, thinking included. The archived core-v1 keeps its old limit."""
    return 4096 if name == "core-v1" else 16384


def make_protocol(tasks, name, max_tokens=None):
    max_tokens = max_tokens or standard_cap(name)
    protocol = {"version": "python-function-v1", "image": IMAGE,
                "max_tokens": max_tokens, "suite": name}
    if name != "core-v1":
        protocol.update(version="python-function-v2", extraction="single-python-fence-v1")
    payload = canonical([tasks, PREFIX, WRAPPER, protocol])
    return {**protocol, "digest": hashlib.sha256(payload.encode()).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["check", "verify", "run"])
    p.add_argument("--suite", type=Path, default=CURRENT)
    p.add_argument("--max-tokens", type=int, help="Default: the standard limit of the suite")
    p.add_argument("--base-url")
    p.add_argument("--model")
    p.add_argument("--author", type=public_author, help="Public GitHub handle for shared results")
    p.add_argument("--out", type=Path)
    p.add_argument("--with-opus", action="store_true", help="Send paid requests to Anthropic")
    args = p.parse_args()
    if args.max_tokens is None:
        args.max_tokens = standard_cap(args.suite.name)
    if not 256 <= args.max_tokens <= 16384:
        p.error("Set a shared output cap between 256 and 16384")
    try:
        tasks = public_tasks(args.suite)
        protocol = make_protocol(tasks, args.suite.name, args.max_tokens)
        print(len(tasks), "tasks;", len(tasks) if args.with_opus else 0,
              "Opus calls if run;", args.max_tokens, "tokens per call;", protocol["digest"])
        if args.action == "verify":
            preflight(tasks)
            print("All references passed. Negative control rejected.")
        if args.action == "run":
            if not args.model or not args.out or not args.base_url:
                p.error("run needs --model, --base-url and --out")
            run(tasks, args, protocol)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as err:
        sys.exit(str(err))


if __name__ == "__main__":
    main()
