# Run 20261223-core-v2-trial-03-xhigh — adamjen

Candidate-only core-v2 run on a local single-GPU box. One attempt per task. Experimental variant: extra thinking (`reasoning_effort=xhigh`) at the frozen 4,096-token cap. Not a standard board run.

## Result

**13/18 passed (72.2%)** — repo logic 4/6 · web state 6/6 · algorithms 3/6.
Formats: 13 fenced, 5 raw. Failed tasks: assignment-count, cyclic-spacing, layered-config, range-count, version-lock. No truncations (all finishes `stop`).

## Reproduce

```bash
git clone https://github.com/aryan0078/qwen4-coding-lab.git
cd qwen4-coding-lab
python3 -m unittest discover -s tests -v          # 67 tests, OK on Python 3.12.9
python3 -m lab.bench check                        # 18 tasks, digest 1aec42e44464c643256d7ecc567c100fe31f5a655144fffaafb5afb0fd30cef9
LAB_REASONING_EFFORT=xhigh python3 -m lab.baseline \
  --base-url <local OpenAI-compatible endpoint>/v1 \
  --model Swift-Qwen4-35B-A3B-Q4_K_M \
  --workers 2 --author adamjen --out runs/adam-trial-03-xhigh
```

Requires Docker (`python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`, pulled fresh for the preflight).

## Settings

- Suite core-v2, 4,096 max tokens per call, single-python-fence-v1 extraction, workers 2 (engine batch slots), temperature default.
- Model: [ukisai/Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B) (UD-Q4_K_M GGUF, swift trunk40 build, filename `swift-qwen4-35b-a3b-trunk40.gguf`; HF source repo/revision unconfirmed) on Strata q4-lite 0.1.77 via llama-swap, 1x RTX 3090.
- Engine thinking: `reasoning_effort=xhigh` via the disclosed `LAB_REASONING_EFFORT` override in `lab/bench.py` (adds `thinking: true` + `reasoning_effort` to the request; default runs unchanged). This run was run after the maintainer allowed extra thinking.
- Harness commit: `8339f0adf3073bdab7e82af6ad82af9a7b700ed8`.
- Inference wall: 179.0 s.

## Deviations and retry history

- Sole deviation: the `xhigh` reasoning setting above. Cap, suite, digest, extraction and workers match the frozen protocol (digest `1aec42e4...` unchanged).
- No retries: single attempt per task, first pass.

## Limitations

- Single attempt per task; no paired Opus comparison; hardware and model variant differ from the lab reference machine (2x RTX 3060, QEngine, Unbound v1.4 A-KF), so this is not a matched replication. Our candidate is the Swift derivative, not stock Qwen4 or Unbound.
- Workers 2 vs the reference's 4 (engine slot limit).

## Credits

Suite, tasks and grader: @aryan0078 and task authors (see CREDITS.md). Report prepared with AI assistance as disclosed in credit.json.
