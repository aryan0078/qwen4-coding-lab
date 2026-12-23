"""A separate score: the model may run its code, see what happened and fix it. Never compare it with a one-shot score.

    python3 -m lab.fix_loop --suite hard-v1 --base-url URL --model NAME --out runs/fix-01

For each task the model answers once, exactly as in the normal test. It then writes its own small checks. Its program
runs on those, and on the example printed in the task if there is one, in the same Docker sandbox. It sees the results,
crashes and time-outs, and may send a new program up to --fixes times. The hidden cases run only after the task is over,
once for the first answer and once for the last, and neither result is ever shown to the model.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import threading
import time
import urllib.request

from . import bench

CHECKS, LONGEST = 8, 700
RUN = """import json,sys,traceback
code,inputs=json.load(sys.stdin)
real,sys.stdout=sys.stdout,sys.stderr
def last(): return traceback.format_exc(limit=-2)[-600:]
ns={}
try: exec(compile(code,'solution','exec'),ns); solve=ns['solve']; broken=None
except BaseException: broken=last()
for x in inputs:
    if broken: line=['error',broken]
    else:
        try: line=['ok',json.loads(json.dumps(solve(x),allow_nan=False))]
        except BaseException: line=['error',last()]
    real.write(json.dumps(line)+'\\n'); real.flush()
"""
ASK_CHECKS = ("Before this is final, you can run your program. Write 3 to 8 small checks whose correct results you can work out "
              "by hand from the task, including edge cases. Reply with only a JSON list like "
              '[{"input": <a value for data>, "expected": <what solve must return>}].')
ASK_FIX = ("I ran your program on your checks. Results:\n\n%s\n\nIf the program is wrong, fix it. If a check was wrong, keep the program. "
           "Reply with the complete final Python program only.")
CUT = "Your reply ran out of room before the program was finished. Think briefly and reply with the complete Python program only."
UNUSABLE = "I could not find exactly one Python program in your reply. Reply with the complete Python program only."


def shown_example(prompt):
    """The worked example printed in the task itself, which the model has already read."""
    found = re.search(r"Example input: (.+)\nExample output: (.+)", prompt)
    if not found:
        return []
    try:
        return [dict(input=json.loads(found[1]), expected=json.loads(found[2]))]
    except ValueError:
        return []


def read_checks(text):
    """The model's own checks. Anything unusable is dropped."""
    text = text or ""
    start, stop = text.find("["), text.rfind("]")
    try:
        rows = json.loads(text[start:stop + 1])
    except ValueError:
        return []
    return [dict(input=r["input"], expected=r["expected"]) for r in rows if isinstance(r, dict) and {"input", "expected"} <= set(r)][:CHECKS]


def try_out(code, checks):
    """Run each check in its own sandbox, so one endless loop does not hide the others. Returns (all agree, report)."""
    def one(check):
        status, got = bench.sandbox(code, [check["input"]], wrapper=RUN)
        if status == "timeout":
            return False, "took too long and was stopped"
        if status != "ok":
            return False, "was stopped: too much time, memory or output"
        kind, value = got
        if kind == "error":
            return False, "crashed:\n" + value
        same = bench.canonical(value) == bench.canonical(check["expected"])
        return same, "returned " + short(value) + (" as you expected" if same else ", but you expected " + short(check["expected"]))
    done = [one(c) for c in checks]
    return all(ok for ok, _ in done), "\n".join(f"Check {i}, input {short(c['input'])}: {what}" for i, (c, (_, what)) in enumerate(zip(checks, done), 1))


def short(value):
    text = json.dumps(value)
    return text if len(text) <= LONGEST else text[:LONGEST] + "... (shortened)"


def chat(messages, args):
    body = dict(model=args.model, max_tokens=args.max_tokens, messages=messages)
    request = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=1800) as reply:
        got = json.load(reply)
    choice = got["choices"][0]
    return choice["message"].get("content") or "", choice.get("finish_reason"), (got.get("usage") or {}).get("completion_tokens") or 0


def solve_task(task, args, talk=chat):
    """The whole conversation about one task. Uses only the prompt, never the hidden cases."""
    messages = [dict(role="user", content=task.get("prefix", bench.PREFIX) + task["prompt"])]
    tokens, steps, first, last, checks = [], [], None, None, None

    def say(text):
        messages.append(dict(role="user", content=text))
    for turn in range(args.fixes + 1):
        text, finish, used = talk(messages, args)
        tokens.append(used)
        answer = dict(text=text, finish=finish)
        first = first or answer
        code = None if finish in ("length", "max_tokens") else bench.extract(text)[0]
        # An unusable reply never replaces a usable program: a person would keep the working file too.
        if code is not None or last is None or last["code"] is None:
            last = dict(answer, code=code)
        if turn == args.fixes:
            steps.append("last answer")
            break
        if code is None:
            steps.append("no usable program")
            messages.append(dict(role="assistant", content=text[:2000] or "(no answer)"))
            say(CUT if finish in ("length", "max_tokens") else UNUSABLE)
            continue
        messages.append(dict(role="assistant", content=text))
        if checks is None:                                  # written once, so they can't be bent to fit a wrong program
            say(ASK_CHECKS)
            text, _, used = talk(messages, args)
            tokens.append(used)
            messages.append(dict(role="assistant", content=text[:20000] or "[]"))
            checks = shown_example(task["prompt"]) + read_checks(text)
        if not checks:
            steps.append("no usable checks")
            break
        agree, report = try_out(code, checks)
        steps.append("checks agree" if agree else "checks disagree")
        if agree:
            break
        say(ASK_FIX % report)
    return dict(first=first, last=last, steps=steps, checks=len(checks or []), calls=len(tokens), first_tokens=tokens[0], tokens=sum(tokens))


def steady(sandbox, tries=6, pause=20):
    """Docker itself can fail for a moment. That is retried; whatever a program did in the sandbox never is."""
    def run(*a, **k):
        for left in reversed(range(tries)):
            try:
                return sandbox(*a, **k)
            except RuntimeError:
                if not left:
                    raise
                time.sleep(pause)
    return run


def score(task, talk_result, protocol):
    first, last = talk_result.pop("first"), talk_result.pop("last")
    before = bench.evaluate(task, first["text"], first["finish"], protocol)[0]
    after = before if last["text"] == first["text"] else bench.evaluate(task, last["text"], last["finish"], protocol)[0]
    return dict(task=task["id"], first_outcome=before, last_outcome=after, **talk_result, first_answer=first["text"], last_answer=last["text"])


def summarize(rows):
    won = [r["task"] for r in rows if r["last_outcome"] == "pass" != r["first_outcome"]]
    lost = [r["task"] for r in rows if r["first_outcome"] == "pass" != r["last_outcome"]]
    return dict(kind="run it and fix it: not comparable with one-shot scores", tasks=len(rows),
                first_answer_passed=sum(r["first_outcome"] == "pass" for r in rows), after_fixing_passed=sum(r["last_outcome"] == "pass" for r in rows),
                failed_requests=sum(r["first_outcome"] == "request_failed" for r in rows), fixed=won, broken=lost, mean_first_tokens=round(sum(r["first_tokens"] for r in rows) / len(rows)),
                mean_tokens=round(sum(r["tokens"] for r in rows) / len(rows)), mean_calls=round(sum(r["calls"] for r in rows) / len(rows), 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--suite", choices=("core-v2", "hard-v1"), default="core-v2")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--fixes", type=int, default=3)
    parser.add_argument("--max-tokens", type=int, default=16384)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tasks = bench.public_tasks(bench.CURRENT.parent / args.suite)
    protocol = bench.make_protocol(tasks, args.suite)
    bench.sandbox = steady(bench.sandbox)
    bench.preflight(tasks)
    args.out.mkdir(parents=True, exist_ok=False)
    began, lock = time.time(), threading.Lock()

    def one(task):
        try:
            row = score(task, solve_task(task, args), protocol)
        except (OSError, ValueError, KeyError, IndexError) as error:         # counted as failed and reported, never retried
            row = dict(task=task["id"], first_outcome="request_failed", last_outcome="request_failed", steps=[repr(error)[:200]],
                       checks=0, calls=0, first_tokens=0, tokens=0)
        with lock, (args.out / "tasks.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(row) + "\n")
        print(task["id"], row["first_outcome"], "->", row["last_outcome"], row["steps"], flush=True)
        return row
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(one, tasks))
    result = dict(summarize(rows), suite=args.suite, model=args.model, fixes=args.fixes, max_tokens=args.max_tokens, minutes=round((time.time() - began) / 60, 1))
    (args.out / "summary.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
