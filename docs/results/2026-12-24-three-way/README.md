# Two training pilots against the unchanged model

24 December 2026 · run by [@aryan0078](https://github.com/aryan0078) with Claude Code · **both pilots did worse**

| Version | Passed | core-v2 | hard-v1 | Cut off at 16,384 tokens | Average tokens per answer |
|---|---|---|---|---|---|
| Unchanged Unbound v1.4 | **90 of 150** (60%) | 73 of 90 | 17 of 60 | 16 | 4,784 |
| Pilot B, project fixes | **54 of 150** (36%) | 50 of 90 | 4 of 60 | 81 | 9,844 |
| Pilot A, puzzles, stopped after one round | 8 of 30 (27%) | 8 of 18 | 0 of 12 | 20 | 11,369 |

Passes per round were 16, 20, 18, 20 and 16 of 30 for the unchanged model, and 12, 10, 11, 10 and 11 for pilot B. Pilot B is **24.0 points lower**, with a 95% interval of 13.3 to 35.3 points lower. Leaving out the flawed `toggle-bipartite` task, it is 23.4 points lower (13.1 to 35.2). We stopped pilot A early to save time. The unchanged model passed 16 in that same round.

Where both versions finished their answer (69 pairs), the unchanged model passed 57 and pilot B passed 54. Most of the loss comes from answers that never finished.

[Totals](summary.json) · [Every outcome](answers.jsonl) · [What we learned](../../FINDINGS.md)

## How it was run

- **Tasks:** 18 `core-v2` and 12 `hard-v1` tasks, one answer per task and round. Up to four answers ran at a time, and the version order changed between rounds. No answer was repeated or dropped, and no request failed.
- **Model:** [`nokeepai/Qwen4-35B-A3B-Unbound-GGUF`](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound-GGUF/tree/5602bf05badf05ff423cefbda65ce652deeab713) at revision `5602bf05badf05ff423cefbda65ce652deeab713`, Q4_K_M, both files checked against their published SHA-256. The two adapters were loaded beside it and switched on per request at full strength.
- **Engine and hardware:** llama.cpp b13643, 2 × RTX 3060 12 GiB, part of the model in system memory.
- **Settings:** temperature 0.7, top-p 0.95, top-k 20, a 16,384-token limit, default reasoning effort, the same seeds for every version.
- **Grading:** the lab's Docker sandbox, on another machine. Cut-off answers count as failures.
- **Interval:** paired by task, 10,000 bootstrap samples over tasks.

## Limits

- The 30 tasks are small, public, single functions, and Claude wrote them. They say little about large codebases.
- One training run per pilot. Another seed could land differently.
- These scores come from llama.cpp at Q4_K_M. Don't compare them directly with the lab's QEngine runs.
- The answers and the model's thinking are not published here, and the adapters have not been released.
- Self-reported. Nobody else has repeated it.
