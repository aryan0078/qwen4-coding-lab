# Hard-v1 · Unbound v1.4 A-KF · repeat run 3 of 4

**Run author and hardware contributor** — [@aryan0078](https://github.com/aryan0078) · 22 December 2026 · 14:46 UTC

**Passed 3 of 12.** Repository logic 0/4, web 1/4, algorithms 2/4. This is one of five runs that together got 10 of 60 answers right. Do not quote it alone. The [main report](../20261222-hard-v1-opus-01/README.md) has every task, the Opus 5.5 result and the limits.

| Task | Outcome | Output tokens |
|---|---|---:|
| cascade-layers | runtime error | 6,824 |
| fair-roster | pass | 4,329 |
| flex-lines | wrong | 5,081 |
| grid-place | pass | 4,290 |
| ignore-rules | runtime error | 5,679 |
| macro-expand | runtime error | 5,033 |
| mini-query | runtime error | 8,015 |
| required-words | runtime error | 5,415 |
| shell-words | runtime error | 5,904 |
| task-order | runtime error | 4,924 |
| toggle-bipartite | pass | 4,074 |
| window-quota | runtime error | 4,890 |

## Known task flaw

- **One task breaks its own rule.** `toggle-bipartite` promises that `span` is at most `nodes`, but its example and 5 of its 16 cases exceed that. A solution that relied on the promise could fail unfairly. Saved rows do not show whether this happened.

## Test bench

- **Lab commit:** [`de75a04`](https://github.com/aryan0078/qwen4-coding-lab/commit/de75a04694669059462d149d7ae569395b3c0b9c) was checked out, with uncommitted changes: the new hard-v1 suite and runner support for it. Those files were committed the next day as [`09240ba`](https://github.com/aryan0078/qwen4-coding-lab/commit/09240bab7a4fa4148d32eaeba13099422bc8105a). The digest in `run.json` confirms the same tasks and limits. That the runner code was otherwise identical is unconfirmed.
- **Local model:** Qwen4-35B-A3B-Unbound v1.4, QEngine A-KF quant. The lab's reference copy is [`jfiekdjdk/Qwen4-35B-A3B-Unbound-v1.4-QEngine-AKF`](https://huggingface.co/jfiekdjdk/Qwen4-35B-A3B-Unbound-v1.4-QEngine-AKF/tree/9eae2a5b4eadf0dfc6f2eb7de31f2c6f9940424b) at revision `9eae2a5b4eadf0dfc6f2eb7de31f2c6f9940424b`. Unconfirmed: the identity comes from checks earlier the same day, and the loaded weights were not hash-checked.
- **Engine and hardware:** QEngine v2.4.0 via llama-swap and a small local proxy, 2 × RTX 3060 12 GiB
- **Reasoning setting for the local model:** server default, no override. In later checks this engine ended thinking at about 4,096 tokens unless a request asked for more, so the model did not use the full limit.
- **Limits:** 16,384 output tokens per answer, thinking included. No answer was cut off. Four requests at a time.
- **Tokens and time:** 7,319 in, 64,458 out, 206.0 seconds of inference
- **Opus:** not called in this run
- **Evidence:** [Settings](run.json) · [Rows](candidate.jsonl) · [Credits](credit.json)
- **AI assistance:** Claude Code, running Opus 5.6, wrote the tasks, operated the run and wrote this report. No independent human review claimed.

```bash
python3 -m lab.baseline --suite benchmarks/hard-v1 --base-url http://127.0.0.1:11434/v1 --model qwen4 --workers 4 --author aryan0078 --out runs/hard-solo-03
```
