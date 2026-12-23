# Reporting a test bench

Every contributor, including one working with AI, should leave enough evidence for another person to repeat the work. Use a public handle if you prefer. The project credits the operator, task authors, reviewers and AI tools separately. Never obtain a display name from a local path, API credential or private chat.

## Public reports only

[Data boundaries](DATA.md) take precedence over every evidence request below. Never submit a private result folder, split manifest, hash, private path, task ID or per-task outcome. The site accepts public core-v2 and [HumanEval+](BENCHMARK.md#run-the-open-humaneval-tests) runs only, and lists them separately. Record the public file guard, development validation and independent audit status separately. Only the custodian can authorize a non-identifying aggregate statement outside this board.

## A report for every change

Copy this into the PR or handoff. When you only ran unit tests, write **Model benchmark not run** and say why. No GPU or paid call is required for documentation, review or unit tests.

```text
Test bench
Author and GitHub handle
Task authors, reviewers and compute credits (with permission)
AI assistance and independent checks
Public harness commit that ran the benchmark, and commands
Public file and data checks, independent audit status or unavailable
Unit tests, reference verification and failures
Live benchmark or reason skipped
Suite and digest
Engine name and exact version
Model file repository, revision, filename and quant
Hardware
Workers, generation limit, reasoning setting, other defaults or overrides, elapsed time
All tasks, per-track passes, strict audit, errors, truncations and aborted runs
Evidence folder, limitations and reproducibility notes
```

## Identify the run exactly

Record these before the run starts. Another person must be able to fetch the same code, model file and engine. If you cannot confirm a value, write "unconfirmed" in the README and say why. Never guess it. `credit.json` accepts only a full commit hash, so if yours is not public, explain that in the README.

| Detail | What to give | Common mistake |
|---|---|---|
| **Harness commit** | The full output of `git rev-parse HEAD` in the clone that ran the benchmark. The commit must be public in this repository or your fork. Run `git status --short` too and describe any local changes. | A local commit that disappeared after a rebase, or the later commit that added the report |
| **Engine** | Name and exact version or build, plus any proxy in front of it. List the settings that affect output. | "Latest", or the proxy without the engine behind it |
| **Model file** | The repository that hosts the file you loaded, its 40-character revision and every filename. For a local conversion, give the source revision, the tool and version, and the file's SHA-256. | Linking the original model when you ran someone's GGUF, GPTQ or other quant |
| **Quant** | The exact label, such as `UD-Q4_K_M` or GPTQ 8-bit, and who made it | "4-bit" |
| **Reasoning setting** | `default`, or the exact value and how you applied it | Leaving it out |

Put short values in `credit.json`, where each field holds up to 200 characters. Put the complete details in the report README. To change the reasoning setting, set `LAB_REASONING_EFFORT` for the run, for example `LAB_REASONING_EFFORT=xhigh`. Your engine must support it. Leave it unset for a paired run with `--with-opus`, because the runner would send the same fields to Opus.

Only claim a score when its evidence files are in the report. Submit a second setting, quant or engine as its own run.

## Submit a measured run

1. Review [benchmark setup](BENCHMARK.md). Use a fresh output folder and run the complete frozen core-v2 suite. Use the public account you want credited. Replace the example alias and port. The local command makes 18 requests to your chosen endpoint. Only select four workers if the endpoint can handle them.

```bash
python3 -m lab.bench check
python3 -m lab.baseline --base-url http://127.0.0.1:8000/v1 --model qwen4 --workers 4 --author YOUR-HANDLE --out runs/trial-01
```

2. Keep raw files in ignored `runs/`. Inspect the output for private identifiers. Create `reports/your-handle/20261222-trial-01/` on your branch using your lowercase GitHub handle and a unique lowercase run ID. Copy the complete sanitized `run.json` and `candidate.jsonl` there. For a paid paired comparison also include `opus.jsonl` and `report.json`. Never include secrets, logs, endpoint URLs, private paths, weights, full responses or reasoning.
3. Add `credit.json` using the [template](../examples/credit-template.json). Fill in the harness commit, model file, quant, engine version and hardware as described in [Identify the run exactly](#identify-the-run-exactly), with a short AI disclosure. Use a preferred public display name or handle. Add a short README with the exact commands you ran, including `--author`, the reasoning setting, independent checks, all deviations, retry history and credit to task creators and reviewers.
4. Run `python3 -m lab.catalog` and `python3 -m unittest discover -s tests -v`. For a local preview run `python3 -m lab.catalog --write` before serving docs. The website index is generated during deployment. Do not commit it or update anyone else's folder.
5. Submit one PR per run. Link the issue and complete the test bench section. A reviewer checks authorship, permissions, task coverage, declared settings, evidence and any claimed replication. Public reports are self-reported unless explicitly replicated. A green test verifies structure, not honesty.

## Same protocol, separate authors

Every run gets its own folder so hundreds of contributors can submit without editing a shared file. Search the website by name, handle, hardware, model or run ID. Each row links to the full evidence. It is a history of experiments, not a ranking of people. Missing Opus results stay blank. HumanEval+ runs use the same folder layout and appear on the [benchmark totals page](https://aryan0078.github.io/qwen4-coding-lab/results.html), never on the core-v2 board. Their `credit.json` commit must match the one in `run.json`. Hard-v1 runs appear there too, as an average per model. The default board uses only core-v2 at the standard 16,384-token limit, or 4,096 for older runs. Report other experimental protocols or different caps in their own issues.

**Extra thinking is allowed.** You can submit a core-v2 run with a non-default reasoning setting, such as `xhigh`. State the exact setting and how you applied it in the report README and the PR. Write "default" if you did not change it. Submit runs with different settings as separate reports, each in its own folder. The suite, prompts, grader and 16,384-token limit stay the same.

For core-v2, the board, `run.json` and protocol digest do not record the reasoning setting, so check each README before comparing runs. Do not present runs with different settings as a matched comparison. If any answer has the outcome `truncated`, say so in the README, because the score then partly measures the limit.

The index recalculates results from individual outcomes. An incomplete or inconsistent run must be explained in the issue and kept out of the comparison board. Do not publish a partial result as a complete run. To correct credit, update only the associated report with the contributor's consent and explain the change in a PR.
