# Research plan

[Project home](../README.md) · [Findings so far](FINDINGS.md) · [Run protocol](RUNS.md) · [Task and compute contributions](../CONTRIBUTING.md)

## The question

At a fixed inference budget, can a model learn to recover from a plausible but wrong edit on a project it has never seen? Once that effect is isolated, does tuning the way Qwen4 reads its existing memory improve it further?

The first deliverable is a baseline that two independent contributors can reproduce. No projected score or schedule is treated as a result.

## Where this stands · 24 December 2026

Two exploratory training pilots made the model worse. They did not follow the H1 design below: they had no matched control arm and used no recovery examples, so they don't test H1. They do change the order of work. [Findings and evidence](FINDINGS.md)

1. **Before any new training:** measure low reasoning effort, adapter strength, and letting the model run and fix its code.
2. **Next training:** preference pairs from the model's own answers, scored per token. At most a third may be "shorter is better" pairs.
3. **Then H1 and H2.** Apply the same stop check to every arm.

**Stop check for every training run.** Before training and every few steps, the model answers a few held-back practice problems. Don't keep a version that leaves more of them unfinished, or writes clearly longer answers, even if its error is lower.

**Release rule.** A trained version must pass more tasks than the unchanged model in the same test, over several rounds, without more cut-off answers. The stricter promotion gate in phase 4 still applies to any claim of improvement on unseen tasks.

## Data boundaries

Follow the [data separation protocol](DATA.md) before collecting data. Public commands accept versioned development suites under `benchmarks/` only. Keep repair examples and all related families out of evaluation. Only the independent offline custodian can freeze and check the pools. Keep private manifests, commands with private paths, task-level details and hashes offline. Public reporting instructions apply only to development runs.

## 0 · Freeze the comparison

Start with 24 development tasks. These diagnose failures and help estimate runtime. They cannot demonstrate parity.

| Track | Eight pilot tasks | Independent evidence of success |
|---|---|---|
| Repository engineering | Four bug fixes, two multi-file features, two compatibility refactors | Regression suite, hidden acceptance checks and blind review of blocking requirements |
| Web and full stack | Four responsive interface tasks, four API and persistence flows | Desktop and mobile browser interaction, keyboard access, data surviving reload, stale responses, failed saves and blinded visual checks where specified |
| Algorithms | Two each covering graphs, dynamic programming, data structures and greedy or mathematical reasoning | Randomized comparisons with a trusted small-input oracle, adversarial cases, large-input time and memory limits |

Choose tasks and difficulty before looking at model results. Start from licensed or original projects. Keep forks, variants, near-duplicates, app templates and algorithm families in a single partition. Reserve independent private or freshly commissioned tasks for confirmation. Exclude public development fixtures and their derivatives from that set.

Record model, tokenizer, quantization, harness, sandbox, tools, decoding settings and task hashes. Preflight one task from each track with two contributors. Proposed initial limits are 32K context, 12K total generated tokens including reasoning, 40 tool calls and 20 minutes per task. Adjust only before the pilot freeze and rerun initial cases. Count truncated or empty responses. Keep text-only and image-assisted conditions separate.

Compare stock and Unbound at the same precision first. Measure the change from Unbound BF16 to A-KF separately. For each failure, record the first observable problem. On development data only, test one intervention at a time, such as supplying the right file path, a public failing check, or an API signature. Repeat the unassisted attempt as a control. A four-sample rescue run can diagnose whether a solution is reachable. Do not combine it with the one-attempt score.

## 1 · Train decisions after a failed edit

**Hypothesis H1.** At equal training compute and supervised tokens, learning from verified recovery steps outperforms learning only from ordinary successful demonstrations.

1. After the custodian verifies the split, use the checked training export with a target of 300 separate problems, 100 per track. Log provenance, license, family and generation recipe. Keep teacher use within applicable permissions.
2. At a reproducible failure, snapshot workspace, visible tool history and remaining budget. Fork two continuations. Try one independently sampled alternative decision or a permitted teacher demonstration. Keep tool access and remaining budget equal.
3. Replay successful branches from clean state. Check edge cases and regressions. Reject test edits that weaken checks, hardcoded outputs, hidden information and irreproducible fixes. Repeat promising forks under multiple seeds. A single lucky completion does not identify the causal action.
4. Train only on verified next actions. Include the visible failure as context. Mask failed actions, user text and tool output from the training loss. Exclude private reasoning, private grader output and hidden tests.

**Example.** An app sorts only the current page. One branch changes the comparator again. Another follows the data flow and sorts before slicing. Test with new page sizes, equal values and missing fields. For transfer, use unrelated projects that require operations in the right order.

| Arm | What changes |
|---|---|
| U | Frozen pinned Unbound |
| S | Rank-8 attention output LoRA on ordinary verified demonstrations |
| R | Same adapter and budget as S, with half the supervised tokens from verified recovery examples |

Start with a ten-step fit and gradient check. Record peak VRAM per card, RAM, training tokens per second and steps per hour. Validate text attention and linear-attention output targets, freeze routing, experts, memory, vision and speculative heads. Try 5e-5 and 1e-4 for one epoch with equal search budgets. Match difficulty and task families across S and R. Confirm the selected configuration across three training seeds. Report R minus S as the main recovery effect and R minus U as the combined effect.

## 2 · Isolate the memory contribution

**Hypothesis H2.** A small change to how Qwen4 reads memory improves generalization to unfamiliar combinations of familiar APIs. Track performance under identifier renaming, library-version changes and novel algorithm problems. A decrease in perplexity alone is insufficient.

The [reference implementation](https://github.com/huggingface/transformers/blob/main/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py) uses a learned hashed bigram and trigram lookup in the second decoder layer. The key projection influences a context-dependent gate. The value projection supplies information. Individual hash rows can be shared by many sequences. This memory is distinct from a speculative decoding cache.

Run `python3 -m lab plan unbound`. At rank 8 the projected cost is 8 × (2,048 + 8,192) for the key and 8 × (2,048 + 2,048) for the value. That totals 114,688 trainable values, or 224 KiB in BF16 before optimizer state and activations. Verify shapes against the loaded model.

| Arm | Experiment |
|---|---|
| A | Freeze the ordinary adapter selected on development tasks, or use U if no adapter wins. |
| B | Add zero-initialized LoRA updates to the two PLE projections. Keep the table frozen. |
| C | Add the same trainable parameter budget to ordinary attention projections. Document any residual mismatch. |
| D | Train a new B-like branch with a fixed permutation of addresses within each lookup head. Supply scrambled values only to the added branch. Leave the original model path intact. |

Match B, C and D on training data, tokens, optimizer steps, hyperparameter search and seeds. Verify equal outputs at zero update. B over A measures the extra training. B over C tests where to put that training. B over D tests whether learned row contents add value beyond stable arbitrary features. D needs a research runtime. Without D, do not attribute a gain specifically to stored knowledge.

If B wins, test key-only and value-only adapters. Only then consider bounded additive changes to 896 rows of width 128 in a reversible side table. Select rows using training-only coverage and gradient agreement across projects. Compare with random frequency-matched rows. Stop on low coverage, interference, or missing transfer. QEngine v2.4.0 excludes direct table LoRA in its [converter](https://github.com/bpx03/QEngine/blob/v2.4.0/docs/convert.md).

## 3 · Scale only what transfers

- Use preference learning only when the same state has reproducibly better and worse continuations. Use execution-based reinforcement learning only where the student has mixed success and the grader resists shortcuts.
- Keep larger inference budgets, rerankers, altered expert routing and recurrent layer reuse in separate compute-matched studies. Record actual latency, memory and energy where available.
- Train against the exact v1.4 source. Test a no-change conversion before a small nonzero adapter. Compare the HF candidate with its converted checkpoint in a separate output directory. A gain that vanishes in deployment must be disclosed.
- Publish null results with the same protocol. Spend the next GPU allocation on the most uncertain comparison that can change a decision.

## 4 · Confirm the result

Use a fresh 90-task development set for selection. Lock one candidate before opening a separate confirmation set. Start planning at 100 tasks per track. Increase that number before unblinding based on paired disagreement and family clustering. For example, 25% disagreement and a five-point target difference require approximately 784 independent paired tasks at 80% power under a simple two-sided normal approximation. Lots of variants from one project do not provide that independence.

The primary metric is the mean of three one-attempt solve rates. Bootstrap paired families within tracks 10,000 times. Report wins, losses, ties, uncertainty, cost, empty outputs and regressions. Repeat with a second agent interface. Keep each training seed separate. For multiple confirmatory claims, preregister a testing order or multiplicity correction.

Proposed promotion gate: at least five percentage points above deployed Unbound, the paired 95% interval above zero, no track down more than three points by point estimate and no new blocking tool-use failures. The track rule screens for regressions. Report its uncertainty separately.

For a permitted Opus 5.5 comparison, lock the exact endpoint, model version, effort, fallback policy, tool access, tasks and budgets. A proposed practical equivalence rule requires the entire paired 95% interval inside ±3 points on this mix. If the interval is wider, report uncertainty. A claim about an individual track needs its own evidence. No local test establishes an official leaderboard score.

## Research behind the experiments

- [Counterfactual Rollout Replay](https://arxiv.org/abs/2609.33875) motivates branching from shared states. Our cheaper supervised adaptation needs its own test.
- [FailForge](https://arxiv.org/abs/2608.08570), [SWE-OPD](https://arxiv.org/abs/2611.21020) and [SWE-Growth](https://arxiv.org/abs/2611.23876) motivate verified repairs and supervision on states the student encounters.
- [Orchard](https://arxiv.org/abs/2605.15040) motivates separating weight changes from inference-time selection.
- [Engram](https://arxiv.org/abs/2601.07372) and [Memory Grafting](https://arxiv.org/abs/2605.20948) study conditional memory. Their pretraining results do not establish a post-training gain here.
- [A community Qwen4 memory-transfer study](https://huggingface.co/blog/Vardaan97/qwen4-reads-deepseek-engram) motivates the permutation control. It measures perplexity.
- [SWE-smith](https://arxiv.org/abs/2504.21798), [Vision2Web](https://arxiv.org/abs/2603.26648), [LiveCodeBench](https://arxiv.org/abs/2403.07974) and [SpecBench](https://arxiv.org/abs/2605.21384) inform independent, executable evaluation across the three tracks.
