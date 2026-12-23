# Qwen4 Coding Lab

[Project website](https://aryan0078.github.io/qwen4-coding-lab/) · [Hugging Face](https://huggingface.co/aryan0078/qwen4-coding-lab) · [Goal tracker](https://github.com/aryan0078/qwen4-coding-lab/issues/18) · [Open tasks](https://aryan0078.github.io/qwen4-coding-lab/#work) · [Findings](docs/FINDINGS.md) · [Report a run](docs/REPORTING.md) · [Colab guide](docs/COLAB.md) · [AI guide](docs/AI_GUIDE.md) · [Credits](CREDITS.md)

[![Sponsor](docs/assets/sponsor.svg)](https://github.com/sponsors/aryan0078?frequency=recurring) [![Buy me a coffee](docs/assets/coffee.svg)](https://github.com/sponsors/aryan0078?frequency=one-time)

Choose a monthly sponsorship or a one-time coffee through GitHub Sponsors. You can also [contribute a benchmark run](docs/REPORTING.md) or [take on an open task](https://aryan0078.github.io/qwen4-coding-lab/#work).

## Goal

**Make Qwen4-35B-A3B-Unbound solve unfamiliar coding tasks more reliably on consumer hardware, then measure how close it gets to Claude Opus 5.5 at a fixed budget.** We study multi-file engineering, frontend and full-stack work, and algorithms. Our first two training pilots made it worse, so the next step is learning from the model’s own answers. [What we learned](docs/FINDINGS.md)

1. **Establish a baseline.** The [first milestone](https://github.com/aryan0078/qwen4-coding-lab/milestone/1) needs eight development tasks per track and two independent reproductions.
2. **Demonstrate improvement.** On fresh tasks, target at least five percentage points above unchanged Unbound, with a paired 95% interval above zero, no track down more than three points by point estimate and no new blocking tool failures.
3. **Measure the remaining gap.** Reserve a parity claim for a preregistered independent comparison whose entire paired 95% interval lies within ±3 percentage points of Opus on the declared task mix. Recheck the final deployment on consumer GPUs.

**Release rule.** We publish a trained version only if it passes more tasks than the unchanged model in the same test, without more cut-off answers. None has yet.

## How we protect unseen tasks

All public scores are development results. The [data separation protocol](docs/DATA.md) keeps training examples, development fixtures and final evaluation families separate. Install the local publication checks before contributing. The offline custodian checks provenance and near-duplicates, freezes the pools and releases only verified training data. The public tests use synthetic records. No private holdout result is available.

## Latest measured result

**Unbound is not at Opus 5.5's level.** On the 12 harder [`hard-v1`](docs/BENCHMARK.md#harder-tasks-hard-v1) tasks it got **10 of 60** answers right over five runs: 0, 3, 2, 3 and 2 of 12. Opus got **12 of 12** in its one run. Claude wrote these tasks, which may favor Opus. [Evidence for all five runs](reports/aryan0078/20261222-hard-v1-opus-01/README.md)

Both suites use small, self-contained tasks. We have not tested large codebases or long agent work.

**Training has not helped yet.** Over five rounds of 30 tasks, unchanged Unbound passed **90 of 150** and our project-trained pilot passed **54 of 150**. It often kept thinking until it ran out of room. [Evidence](docs/results/2026-12-24-three-way/README.md) · [What we learned](docs/FINDINGS.md)

**On the easier core-v2 tasks: Unbound 15/18 (83.3%), Opus 5.5 18/18 (100%).** This first matched run puts Unbound [16.7 points behind](https://aryan0078.github.io/qwen4-coding-lab/#scores). Opus solved every task, so the real gap may be larger. Opus ran through Claude Code, not the API. [Paired evidence](reports/aryan0078/20261222-core-v2-opus-01/README.md)

An earlier Unbound-only run scored [**14/18 passed · 77.8%**](reports/aryan0078/20261222-core-v2/README.md) on core-v2 by [@aryan0078](https://github.com/aryan0078), 22 December 2026. Four slots, 92.3 seconds of inference, one attempt per task. [Full run evidence](reports/aryan0078/20261222-core-v2/README.md) · [Contributor runs](https://aryan0078.github.io/qwen4-coding-lab/#runs)

| Repository logic | Web state | Algorithms | Original six | Harder additions |
|---|---|---|---|---|
| 5/6 | 6/6 | 3/6 | 4/6 | 10/12 |

Seventeen of 18 answers used Markdown fences. The same responses scored 0/18 as raw Python. The grader now extracts a single Python block and records both outcomes. The [first strict run](docs/results/2026-12-22-unbound/README.md) stays archived. The model and serving settings were unchanged.

The [public results panel](https://aryan0078.github.io/qwen4-coding-lab/#scores) separates published stock settings from community runs. Our reference machine has two RTX 3060 GPUs with 12 GiB each, 61 GiB usable system RAM and QEngine v2.4.0 running Unbound v1.4 A-KF at 256K context. No trained weights have been released.

[Research plan](docs/PLAN.md) · [Contribution guide](CONTRIBUTING.md) · [Run protocol](docs/RUNS.md) · [Agent instructions](AGENTS.md)

## Run a coding comparison

The public **core-v2** suite checks 18 generated Python functions against 189 cases. It is a small development suite, separate from the 24-task study and from private external benchmarks. Run from the cloned repo with Python 3.10+.

```bash
python3 -m lab.bench check --with-opus
```

This previews the protocol without spending money. [Follow the setup and benchmark standard](docs/BENCHMARK.md) for Docker verification, candidate-only testing, an opt-in paid Opus comparison, adding versioned suites and submitting results. Open a paired report locally on the [website](https://aryan0078.github.io/qwen4-coding-lab/#benchmark).

You can also run [164 open HumanEval+ tasks from Hugging Face](docs/BENCHMARK.md#run-the-open-humaneval-tests) as a separate suite. See [all published runs](https://aryan0078.github.io/qwen4-coding-lab/results.html).

## Model links

| Hugging Face checkpoint | Role |
|---|---|
| [nokeepai / Unbound v1.4](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound/tree/51d1db697eb4613ba5aa478d485f0df0feb06190) | Training reference. Pin this revision so future releases do not silently change the baseline. |
| [Qwen / Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8) | Stock control at equivalent precision and budget |
| [jfiekdjdk / Unbound v1.4 QEngine A-KF](https://huggingface.co/jfiekdjdk/Qwen4-35B-A3B-Unbound-v1.4-QEngine-AKF/tree/9eae2a5b4eadf0dfc6f2eb7de31f2c6f9940424b) | Third-party quantized deployment control, specific to QEngine |

[Machine-readable pins](models.json) · [Upstream model card](https://huggingface.co/nokeepai/Qwen4-35B-A3B-Unbound/blob/v1.4/README.md) · [QEngine conversion guide](https://github.com/bpx03/QEngine/blob/v2.4.0/docs/convert.md)

## Start in two minutes

Use Python 3.10+ from the repository root. The lab tools use the standard library.

```bash
git clone https://github.com/aryan0078/qwen4-coding-lab.git
cd qwen4-coding-lab
python3 -m unittest discover -s tests -v
python3 -m lab compare examples/base.jsonl examples/candidate.jsonl
```

**No GPU needed.** Inspect both Hugging Face configs and tensor indexes. Only metadata is fetched.

```bash
python3 -m lab plan unbound --rank 8
python3 -m lab plan stock --rank 8
```

The expected projection adapter has 114,688 trainable parameters. The command infers sizes from configuration and checks weight names. Full tensor shape and gradient validation is a separate GPU experiment.

**Already serving a model?** Substitute your local OpenAI-compatible endpoint and served model ID.

```bash
python3 -m lab smoke --base-url http://127.0.0.1:8000/v1 --model qwen4
```

This sends six short public code-reading prompts, with up to 1,024 generated tokens each. It prints per-prompt timing and exact JSON checks. It never runs returned code. Treat failures as a signal to check formatting, reasoning budgets and the endpoint. These public probes do not measure coding ability.

**No local setup?** [Open the notebook in Google Colab](https://colab.research.google.com/github/aryan0078/qwen4-coding-lab/blob/main/notebooks/qwen4_lab.ipynb) and choose **Runtime → Run all**. On a free CPU runtime it runs the checks and a gradient check on a tiny random model. GPU steps are opt-in. [Requirements and data rules](docs/COLAB.md)

## Where we need help

| Available resources | Best first contribution |
|---|---|
| Laptop or CPU | Build an original task with a failing starter, passing reference solution and independent checks. Review leakage and grading. |
| Consumer GPU or existing endpoint | Check the serving stack. Contribute matched baseline runs once the pilot pack is frozen. |
| Large-memory GPU or multi-GPU host | Validate BF16 against quantized inference, profile a ten-step training run, or produce independently verified recovery examples. |
| Cluster | Replicate seeds and matched controls, run paired task shards, or train the memory reader against a capacity-matched control. |

**Most useful right now:** the [five tasks that follow from our findings](docs/FINDINGS.md#where-you-can-help).

[Pick a work item](https://github.com/aryan0078/qwen4-coding-lab/issues). Comment with the experiment, hardware class, time budget and proposed shard. Keep control of your own machines. We do not need access credentials or an internet-facing model server.

## How we judge progress

Compare one submitted solution per task using fixed tools, context, token and time limits. Score each track separately and average the three rates equally. Publish regressions, timeouts, cost and uncertainty. Compare extra sampling and inference tricks separately. A future matched comparison with Claude Opus 5.5 is a research goal. Our scores cannot be substituted for [Artificial Analysis' private FrontierCode-AA evaluation](https://artificialanalysis.ai/evaluations/frontiercode-2-0).

## License and attribution

See [credits, research influences and third-party notices](CREDITS.md). Original code and documentation are licensed under [Apache 2.0](LICENSE). No weights or third-party training sets are included. Follow the upstream model and data licenses and preserve required attribution and notices when distributing derivatives. This community project is independent of Qwen, nokeep, QEngine, Anthropic and Artificial Analysis.
