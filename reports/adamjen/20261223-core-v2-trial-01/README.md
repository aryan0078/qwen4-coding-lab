# Run 20261223-core-v2-trial-01 — adamjen

Candidate-only core-v2 run on a local single-GPU box. One attempt per task, stock protocol.

## Result

**11/18 passed (61.1%)** — repo logic 3/6 · web state 6/6 · algorithms 2/6.
Formats: 16 fenced, 2 raw. Failed tasks: assignment-count, cyclic-spacing, layered-config, merge-bases, range-count, version-lock, weighted-split.

## Reproduce

```bash
git clone https://github.com/aryan0078/qwen4-coding-lab.git
cd qwen4-coding-lab
python3 -m unittest discover -s tests -v          # 28 tests, OK on Python 3.12.9
python3 -m lab.bench check                        # 18 tasks, digest 1aec42e44464c643256d7ecc567c100fe31f5a655144fffaafb5afb0fd30cef9
python3 -m lab.baseline \
  --base-url <local OpenAI-compatible endpoint>/v1 \
  --model Swift-Qwen4-35B-A3B-Q4_K_M \
  --workers 2 --out runs/adam-trial-02
```

Requires Docker (`python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`, pulled fresh for the preflight).

## Settings

- Suite core-v2, 4,096 max tokens per call, single-python-fence-v1 extraction, workers 2 (engine batch slots), temperature default.
- Model: [ukisai/Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B) (UD-Q4_K_M GGUF, swift trunk40 build, filename `swift-qwen4-35b-a3b-trunk40.gguf`; HF source repo/revision unconfirmed) on Strata q4-lite 0.1.77 via llama-swap, 1x RTX 3090.
- Engine thinking: chat-template default (no reasoning_effort override in this run).
- Inference wall: 147.4 s.

## Deviations and experimental variant

- None for this run: frozen protocol, default thinking.
- Experimental (NOT on the comparison board): same endpoint at `reasoning_effort=xhigh` scored **13/18 (72.2%)**, 3m22s, via a one-line payload override (`thinking: true` + `reasoning_effort` added to the request; default runs unchanged). Evidence kept locally; submitted here for disclosure only.

## Retry history

- First baseline attempt failed preflight (Docker image not present locally); image pulled, rerun succeeded.
- First output directory was consumed by the failed preflight; official run uses `runs/adam-trial-02`.

## Limitations

- Single attempt per task; no paired Opus comparison; hardware and model variant differ from the lab reference machine (2x RTX 3060, QEngine, Unbound v1.4 A-KF), so this is not a matched replication. Our candidate is the Swift derivative [ukisai/Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B), not stock Qwen4 or Unbound.
- Exact model comparison: **ours** = ukisai/Swift-Qwen4-35B-A3B, UD-Q4_K_M GGUF (swift trunk40 build), Strata q4-lite 0.1.77, 1x RTX 3090. **Lab reference (14/18)** = jfiekdjdk/Qwen4-35B-A3B-Unbound-v1.4-QEngine-AKF, GPTQ 8-bit, QEngine v2.4.0, 2x RTX 3060 (per that checkpoint's HF tags: gptq, 8-bit, qengine). Quant, runtime and weight variant all differ; base architecture (Qwen4-35B-A3B MoE) and suite/token budget are identical.
- Workers 2 vs the reference's 4 (engine slot limit).

## Correction by adamjen (2026-12-23)

Corrects the two open items from the maintainer review, superseding the maintainer-note guesses below.

- **Harness commit:** confirmed `8339f0adf3073bdab7e82af6ad82af9a7b700ed8` (landed 2026-12-22 17:56 +0530 = 12:26Z; this run started 12:27Z). The `1df8a73...` hash in the original `credit.json` was wrong; the run was on a clean checkout of `8339f0a`.
- **Model file:** filename confirmed from the local model directory: `swift-qwen4-35b-a3b-trunk40.gguf` (UD-Q4_K_M, trunk40). The HF source repo and revision are **unconfirmed** — no download record was found locally, so they are not guessed here. The linked `ukisai/Swift-Qwen4-35B-A3B` repository is the model family page, not the GGUF source.

## Credits

Suite, tasks and grader: @aryan0078 and task authors (see CREDITS.md). Report prepared with AI assistance as disclosed in credit.json.

## Maintainer notes

Added by @aryan0078 on 2026-12-22, with AI assistance from Claude Code, from public evidence. adamjen has not confirmed these notes. The run files and `credit.json` are unchanged.

- **Harness commit:** the commit in `credit.json` (`1df8a73`) is not in this repository or the public fork. The report's 28 unit tests match two published versions, [`7d7b572`](https://github.com/aryan0078/qwen4-coding-lab/commit/7d7b572) and [`3486f00`](https://github.com/aryan0078/qwen4-coding-lab/commit/3486f00). `lab/bench.py` and `lab/baseline.py` are identical in both. Local changes at the time of the run cannot be ruled out.
- **Model file:** the linked model repository has no GGUF files. The served model name matches `Q4_K_M/Swift-Qwen4-35B-A3B-Q4_K_M` in [ukisai/Swift-Qwen4-35B-A3B-GGUF](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF), which is the likely source. The exact file and revision are unconfirmed.
- **Reasoning setting:** this 11/18 run is reported at the default setting. The 13/18 `xhigh` result has no evidence files here and is not on the board.
