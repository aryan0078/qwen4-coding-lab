"""Validate independent contributor folders and build a compact public index."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
from . import bench, compare, open_tests

ROOT = Path(__file__).resolve().parents[1]
SUITES = {name: {t["id"]: t for t in bench.public_tasks(bench.CURRENT.with_name(name))}
          for name in ("core-v2", "hard-v1")}
TASKS = SUITES["core-v2"]
ORIGINAL = {t["id"] for t in bench.public_tasks(bench.SUITE)}
# Published 4,096-token runs stay valid: none of their answers was cut off.
CAPS = {"core-v2": (4096, 16384), "hard-v1": (16384,), open_tests.SUITE: (4096, 16384)}
STATES = {"pass", "wrong", "truncated", "invalid_submission", "invalid_output",
          "runtime_error", "timeout"}
FORMATS = {"raw", "fenced", "truncated", "invalid", "ambiguous"}


def require(check, message):
    if not check:
        raise ValueError(message)


def summary(file, model, tasks, digest):
    rows = compare.load(file)
    require(rows.keys() == tasks.keys(), "Missing or extra tasks")
    ids = set()
    for key, row in rows.items():
        task = tasks[key]
        standard = {"task", "family", "track", "model", "protocol", "outcome",
                    "passed", "seconds", "strict_outcome", "format", "finish",
                    "returned_model", "input_tokens", "output_tokens"}
        require(set(row) in (standard, standard | {"answer_sha256", "cases"}),
                "Unexpected public result fields")
        require(row["protocol"] == digest and row["model"] == model, "Wrong model or protocol")
        require(all(row[k] == task[k] for k in ("track", "family")), "Task metadata mismatch")
        require(row["outcome"] in STATES and row["passed"] == (row["outcome"] == "pass"),
                "Inconsistent task outcome")
        require(row["format"] in FORMATS and row["strict_outcome"] in STATES, "Missing format audit")
        if row["format"] != "fenced":
            require(row["strict_outcome"] == row["outcome"], "Unexplained change in outcome")
        if row["finish"] in ("length", "max_tokens"):
            require(row["outcome"] == "truncated", "Truncation excluded")
        require(isinstance(row["returned_model"], str) and row["returned_model"].strip(), "Missing returned model")
        ids.add(row["returned_model"])
        require(isinstance(row["seconds"], (int, float)) and 0 <= row["seconds"] < 86400, "Invalid latency")
    require(len(ids) == 1 and (model != bench.OPUS or ids == {bench.OPUS}), "Unexpected response model")
    return dict(passed=sum(r["passed"] for r in rows.values()),
                strict=sum(r["strict_outcome"] == "pass" for r in rows.values()),
                fenced=sum(r["format"] == "fenced" for r in rows.values()),
                original=sum(r["passed"] for k, r in rows.items() if k in ORIGINAL),
                hard=sum(r["passed"] for k, r in rows.items() if k not in ORIGINAL),
                tasks=[[k, k in ORIGINAL, r["format"], r["outcome"]] for k, r in sorted(rows.items())],
                tracks={t: sum(r["passed"] for r in rows.values() if r["track"] == t)
                        for t in compare.TRACKS})


def credit(folder, run):
    """Checks shared by every suite."""
    info = json.loads((folder / "credit.json").read_text())
    author = bench.public_author(run["author"])
    require(folder.parent.name == author[1:].lower(), "Folder must match the credited account")
    require(re.fullmatch("[a-z0-9][a-z0-9-]{1,79}", folder.name), "Invalid run ID")
    require(isinstance(run["candidate"], str) and run["candidate"].strip(), "Missing model")
    time = datetime.fromisoformat(run["utc"])
    require(time.utcoffset() is not None and time.utcoffset().total_seconds() == 0, "Expected UTC")
    fields = {"name", "model", "hardware", "runtime", "commit", "ai_assistance"}
    require(set(info) == fields or (run.get("reference") and set(info) == fields | {"opus_via"}),
            "Use the credit.json template")
    require(all(isinstance(s, str) and s.strip() and len(s) <= 200 for s in info.values()), "Invalid credit")
    require(re.fullmatch("[0-9a-f]{40}", info["commit"]), "Use full git commit")
    return dict(author=author, name=info["name"], hardware=info["hardware"], model=info["model"],
                utc=run["utc"], id=folder.name, workers=run.get("workers"),
                wall=run.get("inference_wall_seconds"), limit=run["max_tokens"],
                opus_via=info.get("opus_via"))


def open_entry(folder, run):
    """A HumanEval+ report. Listed apart from core-v2 because the scores are not comparable."""
    require(run.get("max_tokens") in CAPS[open_tests.SUITE], "Wrong suite or limits")
    expected = open_tests.protocol(run["max_tokens"])
    fields = set(expected) | {"author", "utc", "candidate", "task_count", "workers", "harness_commit",
                              "harness_clean", "inference_wall_seconds", "reasoning"}
    require(set(run) == fields, "Unexpected run fields")
    require(all(run[k] == v for k, v in expected.items()) and run["task_count"] == len(open_tests.IDS),
            "Wrong suite or limits")
    require(isinstance(run["reasoning"], str) and re.fullmatch("[a-z0-9_-]{1,20}", run["reasoning"]),
            "State the reasoning setting")
    base = credit(folder, run)
    require(json.loads((folder / "credit.json").read_text())["commit"] == run["harness_commit"],
            "Credit the commit recorded by the runner")
    rows = [json.loads(line) for line in (folder / "candidate.jsonl").read_text().splitlines()]
    require([r.get("task") for r in rows] == open_tests.IDS, "Missing or extra tasks")
    for row in rows:
        require(set(row) == {"task", "model", "protocol", "outcome", "passed", "format", "finish", "seconds",
                             "returned_model", "input_tokens", "output_tokens"}, "Unexpected public result fields")
        require(row["protocol"] == run["digest"] and row["model"] == run["candidate"], "Wrong model or protocol")
        require(row["outcome"] in STATES and row["passed"] is (row["outcome"] == "pass"),
                "Inconsistent task outcome")
        require(row["format"] in FORMATS, "Missing format audit")
        require((row["finish"] in ("length", "max_tokens")) == (row["outcome"] == "truncated"),
                "Truncation mismatch")
        require(isinstance(row["seconds"], (int, float)) and 0 <= row["seconds"] < 86400, "Invalid latency")
    ids = {r["returned_model"] for r in rows}
    require(len(ids) == 1 and all(isinstance(i, str) and i.strip() for i in ids), "Unexpected response model")
    return dict(base, reasoning=run["reasoning"], passed=sum(r["passed"] for r in rows))


def entry(folder):
    run = json.loads((folder / "run.json").read_text())
    fields = {"version", "suite", "image", "max_tokens", "extraction", "digest", "author",
              "utc", "candidate", "reference", "task_count"}
    require(set(run) == (fields if run.get("reference") else
                         fields | {"workers", "inference_wall_seconds"}), "Unexpected run fields")
    base = credit(folder, run)
    require(run["suite"] in SUITES and run["max_tokens"] in CAPS[run["suite"]], "Wrong suite or limits")
    tasks = SUITES[run["suite"]]
    digest = bench.make_protocol(list(tasks.values()), run["suite"], run["max_tokens"])["digest"]
    require(run["version"] == "python-function-v2"
            and run["task_count"] == len(tasks) and run["digest"] == digest and run["image"] == bench.IMAGE
            and run["extraction"] == "single-python-fence-v1", "Wrong suite or limits")
    require(run["reference"] in (None, bench.OPUS), "Unsupported comparison")
    result = summary(folder/"candidate.jsonl", run["candidate"], tasks, digest)
    pair = run["reference"] is not None
    require((folder/"opus.jsonl").exists() == pair, "Reference arm mismatch")
    opus = summary(folder/"opus.jsonl", bench.OPUS, tasks, digest)["passed"] if pair else None
    return dict(base, opus=opus, **result)


def reports(root):
    found = {name: [] for name in CAPS}
    seen = set()
    for folder in sorted(root.glob("*/*")):
        require(folder.is_dir() and not folder.is_symlink(), "Expected author/run directories")
        run = json.loads((folder / "run.json").read_text())
        is_open = run.get("suite") == open_tests.SUITE
        row = open_entry(folder, run) if is_open else entry(folder)
        key = (row["author"].lower(), row["utc"])
        require(key not in seen, "Duplicate author and time")
        seen.add(key)
        found[run["suite"]].append(row)
    return {name: sorted(x, key=lambda r: r["utc"], reverse=True) for name, x in found.items()}


def build(root):
    return reports(root)["core-v2"]


def totals(found):
    """Everything the public totals page shows, derived only from validated reports."""
    data = {key: {"tasks": len(SUITES[name]), "cases": sum(len(t["cases"]) for t in SUITES[name].values()),
                  "runs": found[name]} for key, name in (("core", "core-v2"), ("hard", "hard-v1"))}
    data["open"] = {"tasks": len(open_tests.IDS), "cases": open_tests.CASES, "runs": found[open_tests.SUITE]}
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Build the ignored website index")
    args = parser.parse_args()
    data = reports(ROOT / "reports")
    print("Validated reports:", ", ".join(f"{name} {len(x)}" for name, x in data.items()))
    if args.write:
        (ROOT/"docs/board.json").write_text(json.dumps(data["core-v2"], ensure_ascii=False), encoding="utf8")
        (ROOT/"docs/totals.json").write_text(json.dumps(totals(data), ensure_ascii=False), encoding="utf8")
