# Compare your model with Claude Opus 5.5

[Project website](https://aryan0078.github.io/qwen4-coding-lab/#benchmark) · [Suite files](../benchmarks/core-v2) · [Model revisions](../models.json) · [Protocol for larger studies](RUNS.md)

`core-v2` is a public, single-turn Python function benchmark with 18 tasks and 189 cases. Six original tasks are unchanged. Twelve additional tasks cover constraints, scheduling, transactional state, caching, cursor pagination, graph search, interval updates and dynamic programming. A model must solve all cases of a task in one submission. The tracks cover dependency and configuration logic, web application state and routing, and algorithms. There are no repository tools or browser sessions in this suite. The [24-task study](PLAN.md) is separate. A public development score has a ceiling, can be contaminated and cannot demonstrate broad parity.

**Versions.** Use `--suite benchmarks/core-v1` to reproduce the archived six-task raw Python protocol. The historical [first run](results/2026-12-22-unbound/README.md) stays separate. Default commands use core-v2. The digest changes with version, suite, cases or output cap.

**Token limit.** Every suite gives each answer 16,384 output tokens by default, and thinking counts toward it. Reasoning models often need more than the earlier 4,096. The archived core-v1 keeps 4,096. Runs published with 4,096 stay on the board because none of their answers was cut off, so a higher limit would not have changed them. Each run shows its limit. Set your engine's context window to at least 20,000 tokens per slot.

## Harder tasks: hard-v1

`core-v2` can be solved completely, so it cannot show how far ahead a perfect model is. [`hard-v1`](../benchmarks/hard-v1) is a separate suite of 12 longer tasks. Each asks for a small, exact version of a real system, where one missed rule fails a case.

In a first trial with a 4,096-token limit, 10 of 12 answers from Unbound and 3 of 12 from Opus 5.5 were cut off, so that trial measured the limit more than the skill.

| Track | Tasks |
|---|---|
| `repo` | ignore-file rules, macro expansion with hide sets, shell word expansion, SQL with NULL logic, joins and grouping |
| `web` | CSS cascade with layers, event-loop order, grid auto-placement, flexible lengths as exact fractions |
| `algo` | counting very long strings with an automaton, bipartite checks while edges come and go, selection under window quotas, roster assignment with squared loads |

```bash
python3 -m lab.bench verify --suite benchmarks/hard-v1
python3 -m lab.baseline --suite benchmarks/hard-v1 --base-url http://127.0.0.1:8000/v1 --model qwen4 --workers 4 --author YOUR_HANDLE --out runs/hard-01
python3 -m lab.pair_claude_code --suite benchmarks/hard-v1 --base-url http://127.0.0.1:8000/v1 --model qwen4 --author YOUR_HANDLE --out runs/hard-pair-01
```

**How answers were checked.** Random inputs were compared with an independent implementation: Git, clang, bash and dash, SQLite, Chrome, Node.js, or brute force for the `algo` tasks. The larger `algo` cases are beyond brute force, so their answers come from the reference alone. In three of 4,000 random grid layouts Chrome skipped a free slot that the CSS rules allow. A second implementation agreed with the reference on 1,500 more layouts. No published case depends on that difference.

**Known flaw.** The brief of `toggle-bipartite` promises that `span` is at most `nodes`, but its example and 5 of its 16 cases exceed that, so a solution that relied on the promise could fail unfairly. The suite stays as it was run, because changing it would break the link to its results. State the score without this task too. A corrected task belongs in a new suite version.

**Limits.** Claude Opus 5.6 wrote the briefs, references and cases, which may favor Claude models. Twelve tasks is a small sample, and the suite is public, so later models may have seen it. Never mix or compare hard-v1 and core-v2 scores. Scores vary between runs, so publish every complete run you make, not only the best. The [totals page](https://aryan0078.github.io/qwen4-coding-lab/results.html) shows the average.

## Data boundaries

Follow the [data separation protocol](DATA.md) before collecting data. Public commands accept versioned development suites under `benchmarks/` only. Keep repair examples and all related families out of evaluation. Only the independent offline custodian can freeze and check the pools. Keep private manifests, commands with private paths, task-level details and hashes offline. Public reporting instructions apply only to development runs.

## Preview and verify

Use Python 3.10+ and Docker with Linux containers on an isolated, disposable worker. Review task sources before running them. Run from the repository root. The first command validates the suite and prints the call count and protocol digest without contacting any model.

```bash
python3 -m lab.bench check --with-opus
docker pull "$(python3 -c 'from lab.bench import IMAGE; print(IMAGE)')"
python3 -m lab.bench verify
```

The worker runs one fresh container for each submission. The pinned Python image has no network, a read-only filesystem, an unprivileged user, no host mounts, dropped capabilities, resource limits and a wall timeout. Only code and case inputs are sent to it. Expected answers stay outside. [Docker isolation](https://docs.docker.com/engine/security/) has limits. Use a disposable VM without sensitive data for untrusted workloads. Avoid privileged daemons on shared production machines.

## Run locally or choose a paid comparison

Start a trusted OpenAI-compatible chat endpoint. Substitute its actual base URL and model ID. Set a scoped `LAB_API_KEY` only if your endpoint requires one. Use HTTPS or loopback with credentials. The candidate endpoint can itself be billable. A preflight checks every reference and a known wrong solution before sending any model calls.

```bash
python3 -m lab.bench run --base-url http://127.0.0.1:8000/v1 --model qwen4 --out runs/local-01
```

For the **paid** comparison, set `ANTHROPIC_API_KEY` privately in your environment or secret manager. Do not include a key in an issue, CLI argument or committed file. The following sends 18 calls to each endpoint. At the default cap, each arm can generate at most 294,912 output tokens (18 × 16,384) plus input costs. Review [current Anthropic pricing and access](https://platform.claude.com/docs/en/models/opus-5-5/overview) before running.

```bash
python3 -m lab.bench run --base-url http://127.0.0.1:8000/v1 --model qwen4 --with-opus --out runs/pair-01
python3 -m lab compare runs/pair-01/opus.jsonl runs/pair-01/candidate.jsonl
```

The runner uses Anthropic Messages with model ID `claude-opus-5-5` and provider-default effort. It checks the returned ID and never silently substitutes another model. The candidate endpoint must return a consistent model ID. Confirm any alias manually. The common limit is 16,384 generated tokens per request, including reasoning, as enforced by the provider. Changing `--max-tokens` changes the digest. Tokenizers, default effort and compute may differ. There is no claim of equal inference FLOPs or of matching Artificial Analysis settings.

Both arms see the exact same task brief, with no cases or reference code in the request. Order alternates by task. The v2 grader accepts raw Python or exactly one complete Markdown block tagged python, python3, py or untagged. Backtick and tilde fences are supported. Surrounding prose is ignored for a single block. Missing closing fences, multiple blocks, other languages, empty submissions and truncations fail. The grader does not repair code or pick a winning snippet. For a fenced reply the same answer is also evaluated verbatim in a separate container. Only the extracted result contributes to the primary score. See `format` and `strict_outcome` in each row. The same parser and limits apply to both endpoints. Truncation, invalid submissions and execution timeouts count as failures. Transport errors abort the comparison. Do not selectively retry failed tasks. Document aborted attempts and start a complete new run in a fresh directory. No generated source or hidden reasoning is persisted by the runner.

### Use a Claude Code login instead of an API key

`lab.pair_claude_code` asks Opus 5.5 through Claude Code. Sign in with `claude auth login`. Your Claude Code version must support Opus 5.5, or point `--claude` at one that does. It uses your Claude plan's allowance.

```bash
python3 -m lab.pair_claude_code --base-url http://127.0.0.1:8000/v1 --model qwen4 --author YOUR-HANDLE --out runs/pair-01
```

Each task gets a fresh session with no tools or project files, at medium effort and the same token limit as your model. Claude Code adds several hundred tokens of its own text to each prompt, so this is not identical to an API run. Say so in the report by adding `"opus_via": "Claude Code VERSION"` to `credit.json`. The website shows it beside the gap.

## Read and publish results

- `run.json` records the UTC run time, model labels, image, cap, task count and protocol digest. The digest covers suite content, prompt prefix, wrapper, version and limits. It does not record the git commit, engine version, model file, quant or reasoning setting. [Record those yourself](REPORTING.md#identify-the-run-exactly) before the run.
- `candidate.jsonl` and, when paired, `opus.jsonl` have one outcome per task with duration, model ID and token usage when provided. Inspect them for identifiers before sharing.
- `report.json` is written only for a completed pair. Open it in [the local report viewer](https://aryan0078.github.io/qwen4-coding-lab/#benchmark). Positive delta means the candidate scored higher. A single additional pass changes the 18-task average by 5.56 points. Treat the interval as exploratory.
- For a public submission pass `--author YOUR-HANDLE` and follow the [test bench and credit requirements](REPORTING.md). One folder per run keeps contributions independent. The site computes scores from all 18 task rows at the default cap. Submit actual Opus rows for a paired result. Never estimate them.
- For parallel candidate-only runs use `python3 -m lab.baseline --base-url http://127.0.0.1:8000/v1 --model qwen4 --author YOUR-HANDLE --workers 4 --out runs/local-02`. Concurrency affects timing. The paired command uses sequential requests.

## Run the open HumanEval+ tests

[HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus) by EvalPlus adds 164 public Python tasks and 125,033 checks. It is a separate suite. Its scores are never mixed with core-v2.

```bash
python3 -m lab.open_tests check
python3 -m lab.open_tests verify
python3 -m lab.open_tests run --base-url http://127.0.0.1:8000/v1 --model qwen4 --workers 4 --author YOUR-HANDLE --out runs/open-01
```

- `check` downloads an 11 MB file from a pinned revision into ignored `runs/` and confirms its SHA-256. `verify` runs every reference and a wrong answer for each task in Docker, which took about a minute on an 8-core laptop. `run` sends 164 requests of up to 16,384 tokens each.
- The downloaded Python is read as data on your machine. Model answers and reference code run only in Docker.
- `run.json` records the lab commit, whether the clone had local changes, and the reasoning setting. Use a clean, public commit. For six tasks with very large answers, the comparison runs inside the container.
- We changed one task. The published check for `HumanEval/32` cannot accept a correct answer, so we test that the answer is a root of the polynomial. We skip 4 of its 886 inputs because the published reference fails them. The prompt and sandbox also differ from EvalPlus, so do not compare these scores directly with its leaderboard.
- These problems have been public since 2021. Models may have trained on them. Never use them, or answers to them, for training here.

To share a run, follow the [reporting guide](REPORTING.md). It appears on the [benchmark totals page](https://aryan0078.github.io/qwen4-coding-lab/results.html).

## Run it and fix it, a separate score

The normal test gives one try, and the model can't run its code. This one lets it check its own work:

1. The model answers as usual. That first answer is scored too.
2. It writes a few small checks of its own. Any example printed in the task is added.
3. Its program runs on those checks in Docker. It sees wrong results, crashes and timeouts, and may send a fix, up to three times.
4. The last program is scored. The hidden cases are never shown to it.

```bash
python3 -m lab.fix_loop --suite core-v2 --base-url http://127.0.0.1:8000/v1 --model qwen4 --out runs/fix-01
```

`summary.json` gives both scores, the tasks that fixing gained or broke, and the tokens used. **Never compare the fixed score with a one-attempt score**, including the Opus results. Opus has not run this test yet. `tasks.jsonl` holds the model's answers, so review it before sharing.

## Add a benchmark

1. Propose what ability the suite isolates and why existing tasks miss it. Check for overlap. Use a new version directory such as `benchmarks/my-suite-v1/`. Keep published versions immutable. For one proposed task, submit it to a draft suite issue until enough tasks exist to balance all tracks.
2. Follow [a working example](../benchmarks/core-v2/route-match.json). Submit one JSON file per task. Its name without extension must equal its ID. Use lowercase ASCII IDs and family IDs starting with a letter, 2–64 characters, with digits and hyphens allowed. Each family appears once. Supply equally many tasks for `repo`, `web` and `algo`, at least two each.
3. Require exactly `id`, `family`, `track`, `author`, `license`, `origin`, `prompt`, `reference`, `cases`. Use original Apache-2.0 contributions with verifiable provenance. Disclose AI help. No scraped benchmarks, answer leakage, secrets, external services, runtime dependencies or model-specific hints.
4. Write a deterministic, self-contained brief of up to 4,000 characters defining input, output, bounds, ties and edge behavior. Use a standard-library Python reference up to 16,000 characters. Every case has only `input` and `expected`. Supply 5–100 distinct inputs with at least two distinct outputs. The canonical cases JSON must fit 32,000 characters. Exact JSON comparison ignores object key order and distinguishes booleans, integers and decimal forms. Avoid floating tolerances.
5. Show a plausible wrong solution caught by a case, a manually checked boundary and an independent reference review. Automated validation checks structure. Human review checks correctness, licensing, novelty, difficulty and shortcuts. Keep AI-generated task variants in their original family.

```bash
python3 -m lab.bench check --suite benchmarks/my-suite-v1
python3 -m lab.bench verify --suite benchmarks/my-suite-v1
python3 -m unittest discover -s tests -v
```

Name the directory with lowercase letters, digits and hyphens ending in `-v1`, `-v2` or the next positive integer version. CI validates the structure of every suite on PRs and verifies references in Docker on pushes to main. Use the same `--suite` with `run`. Cross-suite comparisons are invalid. Open a PR with the digest, validation outputs and credit details. Keep sealed research tasks off GitHub.
