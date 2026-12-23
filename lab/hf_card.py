"""Write the Hugging Face page from validated reports, so its scores match the website."""
import argparse
from pathlib import Path
from . import catalog

REPO = "https://github.com/aryan0078/qwen4-coding-lab"
SITE = "https://aryan0078.github.io/qwen4-coding-lab/"
PAGE = "https://huggingface.co/aryan0078/qwen4-coding-lab"


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|").replace("<", "&lt;")


def table(runs, total, paired):
    head = ["Model", "Contributor", "Hardware", "Score"] + (["Opus 5.5, same run"] if paired else []) + ["Date", "Evidence"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in sorted(runs, key=lambda r: (-r["passed"], r["utc"])):
        model = r["model"].split(" (")[0]
        row = [cell(model), f"[{r['author']}](https://github.com/{r['author'][1:]})", cell(r["hardware"]),
               f"**{r['passed']}/{total}** ({r['passed'] / total:.1%})"]
        if paired:
            row.append("Not run" if r["opus"] is None else f"{r['opus']}/{total}")
        row += [r["utc"][:10], f"[Report]({REPO}/tree/main/reports/{r['author'][1:].lower()}/{r['id']})"]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def gap(runs, total):
    pairs = [r for r in runs if r["opus"] is not None]
    if not pairs:
        return "No matched Opus 5.5 run has been published yet."
    r = max(pairs, key=lambda r: r["utc"])
    points = (r["opus"] - r["passed"]) / total * 100
    text = (f"In the latest matched run, {cell(r['model'].split(' (')[0])} solved {r['passed']} of {total} tasks and "
            f"Opus 5.5 solved {r['opus']}. ")
    text += f"That is **{points:.1f} percentage points behind**." if points > 0 else f"The difference is {-points:.1f} points."
    if r["opus"] == total:
        text += " Opus solved every task, so the real gap may be larger."
    if r["opus_via"]:
        text += " Opus ran through Claude Code, not the API."
    return text


def harder(runs, total):
    """Count every hard-v1 run, never the best one, because scores vary between runs."""
    pair = next((r for r in runs if r["opus"] is not None), None)
    if not pair:
        return ""
    same = [r for r in runs if (r["author"], r["model"]) == (pair["author"], pair["model"])]
    right, answers = sum(r["passed"] for r in same), len(same) * total
    lead = "**Not at Opus level.** " if right / answers < pair["opus"] / total else ""
    return (f"{lead}On the {total} harder tasks, {cell(pair['model'].split(' (')[0])} got **{right} of {answers}** answers right "
            f"over {len(same)} run{'s' * (len(same) != 1)}. Opus 5.5 got **{pair['opus']} of {total}** in one run. "
            "Claude wrote these tasks, which may favor Opus.\n\nCore-v2 is easier. ")


def card(found):
    data = catalog.totals(found)
    c, h, o = data["core"], data["hard"], data["open"]
    return f"""---
license: apache-2.0
language:
- en
tags:
- code
- benchmark
- evaluation
- qwen4
---

# Qwen4 Coding Lab

An open project to make Qwen4-35B-A3B better at coding on consumer GPUs, and to measure how far it still is from Claude Opus 5.5.

**[Website]({SITE}) · [GitHub]({REPO}) · [All results]({SITE}results.html) · [Submit a run]({REPO}/blob/main/docs/REPORTING.md) · [Sponsor](https://github.com/sponsors/aryan0078)**

> **No trained weights are here yet.** An adapter will be added only after it beats the unchanged model on problems it never trained on. Until then, this page tracks the benchmarks.

## Gap to Opus 5.5

{harder(h["runs"], h["tasks"])}{gap(c["runs"], c["tasks"])}

All of these are small, self-contained tasks. Large codebases and long agent work have not been tested.

## Hard-v1: {h["tasks"]} harder tasks

{table(h["runs"], h["tasks"], True)}

## Core-v2: {c["tasks"]} tasks written for this lab

{table(c["runs"], c["tasks"], True)}

## HumanEval+: {o["tasks"]} open tasks

{table(o["runs"], o["tasks"], False)}

HumanEval+ comes from [EvalPlus](https://huggingface.co/datasets/evalplus/humanevalplus). Its problems have been public since 2021, so models may have trained on them. Scores from different suites can't be compared.

## How to read these scores

- Contributors run the benchmarks themselves. Each report links its settings and per-task outcomes.
- Every task gets one attempt, and answers are graded in Docker. Answers that are cut off count as failures.
- These are small development suites. The same model can score a task or two differently from run to run.

## Models we test

- [Unbound v1.4](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound/tree/v1.4) by nokeepai, our main reference model
- [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) by the Qwen team, the original model

[Full credits]({REPO}/blob/main/CREDITS.md). The lab's code is Apache 2.0. The linked models and datasets keep their own licenses.

<sub>Generated from the published reports with `python3 -m lab.hf_card`.</sub>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(card(catalog.reports(catalog.ROOT / "reports")))
    print("Wrote", args.out)


if __name__ == "__main__":
    main()
