# Hard-v1 · Unbound v1.4 A-KF against Opus 5.5

**Run author and hardware contributor** — [@aryan0078](https://github.com/aryan0078) · 22 December 2026 · 14:34 UTC

**Unbound passed 0 of 12 tasks in this run. Opus 5.5 passed 12 of 12.** Unbound then ran four more times and passed 3, 2, 3 and 2. Over all five runs it got **10 of 60 answers right**, an average of 2 of 12. Opus ran once.

Unbound is not at Opus level on these tasks.

| Task | Unbound, this run | [Run 1](../20261222-hard-v1-01/README.md) | [Run 2](../20261222-hard-v1-02/README.md) | [Run 3](../20261222-hard-v1-03/README.md) | [Run 4](../20261222-hard-v1-04/README.md) | Opus 5.5 |
|---|---|---|---|---|---|---|
| cascade-layers | wrong | runtime error | runtime error | runtime error | runtime error | pass |
| fair-roster | wrong | pass | pass | pass | runtime error | pass |
| flex-lines | wrong | pass | wrong | wrong | pass | pass |
| grid-place | wrong | pass | wrong | pass | wrong | pass |
| ignore-rules | wrong | runtime error | wrong | runtime error | runtime error | pass |
| macro-expand | runtime error | wrong | runtime error | runtime error | runtime error | pass |
| mini-query | runtime error | runtime error | runtime error | runtime error | runtime error | pass |
| required-words | wrong | wrong | runtime error | runtime error | pass | pass |
| shell-words | runtime error | wrong | runtime error | runtime error | wrong | pass |
| task-order | runtime error | runtime error | runtime error | runtime error | wrong | pass |
| toggle-bipartite | wrong | runtime error | pass | pass | wrong | pass |
| window-quota | runtime error | runtime error | wrong | runtime error | runtime error | pass |

## Limits

- **Do not read this as "100 points behind".** The paired run was Unbound's worst of five. Use the five-run total.
- **Opus is at the maximum**, so these tasks cannot show how much further ahead it is.
- **Claude wrote the tasks**, references and cases, which may favor Claude models.
- **Twelve small tasks.** They are self-contained functions. They say nothing direct about large codebases, library knowledge or long agent work.
- **One task breaks its own rule.** `toggle-bipartite` promises that `span` is at most `nodes`, but its example and 5 of its 16 cases exceed that. A solution that relied on the promise could fail unfairly. Saved rows do not show whether this happened. Without this task Unbound has 8 of 55 over five runs and Opus 11 of 11.
- **All or nothing.** One wrong case fails a task, so a near miss counts as zero.
- **Opus ran through Claude Code, not the API**, which adds some text of its own to each request.
- This is a self-reported public development run without independent replication.

## Test bench

- **Lab commit:** [`de75a04`](https://github.com/aryan0078/qwen4-coding-lab/commit/de75a04694669059462d149d7ae569395b3c0b9c) was checked out, with uncommitted changes: the new hard-v1 suite and runner support for it. Those files were committed the next day as [`09240ba`](https://github.com/aryan0078/qwen4-coding-lab/commit/09240bab7a4fa4148d32eaeba13099422bc8105a). The digest in `run.json` confirms the same tasks and limits. That the runner code was otherwise identical is unconfirmed.
- **Local model:** Qwen4-35B-A3B-Unbound v1.4, QEngine A-KF quant. The lab's reference copy is [`jfiekdjdk/Qwen4-35B-A3B-Unbound-v1.4-QEngine-AKF`](https://huggingface.co/jfiekdjdk/Qwen4-35B-A3B-Unbound-v1.4-QEngine-AKF/tree/9eae2a5b4eadf0dfc6f2eb7de31f2c6f9940424b) at revision `9eae2a5b4eadf0dfc6f2eb7de31f2c6f9940424b`. Unconfirmed: the identity comes from checks earlier the same day, and the loaded weights were not hash-checked.
- **Engine and hardware:** QEngine v2.4.0 via llama-swap and a small local proxy, 2 × RTX 3060 12 GiB
- **Reasoning setting for the local model:** server default, no override. In later checks this engine ended thinking at about 4,096 tokens unless a request asked for more, so the model did not use the full limit.
- **Limits:** 16,384 output tokens per answer, thinking included. No answer was cut off. Four requests at a time.
- **Opus:** `claude-opus-5-5` through Claude Code 2.1.354 on a Claude subscription login. Medium effort. An empty system prompt, no tools, settings or project files, and a fresh session in an empty folder for each task. Every reply reported `claude-opus-5-5`.
- **Tokens:** Unbound 7,319 in and 60,582 out. Opus 17,244 in and 40,394 out, including the text Claude Code added.
- **Evidence:** [Settings](run.json) · [Unbound rows](candidate.jsonl) · [Opus rows](opus.jsonl) · [Comparison](report.json) · [Credits](credit.json)

## Other attempts, not in the totals

- **First trial, 4,096-token limit:** Unbound 0/12 and Opus 9/12. Ten Unbound answers and three Opus answers were cut off, so the limit was raised to 16,384 for both before this run.
- **More thinking:** one Unbound run that asked the engine for 12,288 thinking tokens passed 3/12. Its files were lost in a restart, so there is no evidence to publish.
- **Spot checks:** a few single answers were requested between runs to see how they failed. Some passed. None are counted.

**AI assistance:** Claude Code, running Opus 5.6, wrote the tasks and scripts, operated the runs and wrote this report. No independent human review claimed.

```bash
python3 -m lab.pair_claude_code --suite benchmarks/hard-v1 --base-url http://127.0.0.1:11434/v1 --model qwen4 --author aryan0078 --out runs/hard-pair-02
```
