# What we have learned so far

[Project home](../README.md) · [Research plan](PLAN.md) · [Open tasks](https://aryan0078.github.io/qwen4-coding-lab/#work)

**In short: our first two training attempts made the model worse.** Neither is released. This page says what happened, what we think went wrong and what would help next, so nobody has to repeat it. Updated 24 December 2026.

## What we tried

| | Pilot A | Pilot B |
|---|---|---|
| Learned from | 870 contest puzzles from [OpenCodeReasoning-2](https://huggingface.co/datasets/nvidia/OpenCodeReasoning-2), answers by DeepSeek R1 | 480 examples: about a quarter puzzles, the rest real project fixes from [Open-SWE-Traces](https://huggingface.co/datasets/nvidia/Open-SWE-Traces), written by Qwen3.8-Flash-Next |
| Method | LoRA rank 16 on the attention layers, 8,192-token window, learning rate 3e-5 | Same |
| Kept | Step 100 of 218 | Step 93 of 120 |
| Error on held-back puzzles | 0.804 → 0.564, 30% lower | 0.819 → 0.612, 25% lower |
| Error on held-back projects | not measured | 0.537 → 0.482, 10% lower |
| **Coding tasks passed** | **8 of 30** (unchanged: 16) | **54 of 150** (unchanged: 90) |

[Full evidence for the comparison](results/2026-12-24-three-way/README.md)

## What went wrong

**Both pilots often stopped finishing their answers.** The unchanged model hit the 16,384-token limit in 16 of 150 answers, pilot B in 81 of 150 and pilot A in 20 of 30.

**Lower training error hid it.** Both pilots predicted held-back solutions better, and both solved fewer tasks. Don't use that number as evidence of better coding.

**The likely cause is not proven.** Both pilots were trained to copy another model's thinking word for word. Our training examples all ended properly and none was longer than about 6,700 tokens, so overlong examples don't explain it. Another author [compared both choices](https://huggingface.co/wolfiesch/Qwen4-35B-A3B-omp-v3-lora) on 100 tasks and got 76 with the thinking masked and 68 without. That gap is borderline, and training on the thinking still beat their base model.

## Where the unchanged model loses points

Over five rounds of 30 tasks, it lost 60 points:

- **35 on 18 tasks it sometimes passes.** Answering these reliably would take it from 60% to 83%. That is a ceiling, not a forecast.
- **25 on 5 tasks it never passed:** `cascade-layers`, `mini-query`, `shell-words`, `task-order` and `window-quota`.

Of the 60 failures, 30 were wrong answers, 16 were cut off, and 14 crashed or hit a time or memory limit. Correct answers averaged about 2,200 tokens and failures about 8,600.

## What other people report

Their numbers, not ours. Different tests, mostly one training run each.

- **Learn from your own answers.** [Swiftfly 2.0](https://huggingface.co/Safasfly/Swiftfly-2.0-Qwen4-35B-A3B) used pairs of the model's own better and worse answers, and reports higher accuracy with fewer tokens.
- **Shorter isn't always better.** [Swiftfly 1.0](https://huggingface.co/Safasfly/Swiftfly-Qwen4-35B-A3B) learned only from short-over-long pairs. Its author says it sometimes skipped needed checks, and it fell from 20 to 17 of 30 on AIME 2025.
- **Few pairs can backfire.** [omp-lora](https://github.com/wolfiesch/omp-lora) tried 120 pairs and dropped from 59 to 45 of 100 tasks.
- **Strength matters.** One omp-lora adapter passed 27 of 36 runs at full strength and 35 of 36 at half. Its base model passed 47 of 48.
- **Score each side per token.** [SimPO](https://arxiv.org/abs/2405.14734) reports long, repetitive output when length normalisation is removed.
- **Pick short correct answers.** [SEER](https://arxiv.org/abs/2509.14093) keeps the shortest correct answer out of three, then drops unusually long ones.

## What we are doing next

1. **Free options first:** the unchanged model at low reasoning effort, and pilot B at half strength.
2. **Let it run its code.** A separate test where the model can check and fix its own program. [How it works](BENCHMARK.md#run-it-and-fix-it-a-separate-score)
3. **Train on its own answers.** Pairs of a short correct answer against one that was wrong or never finished, scored per token. Training stops if practice answers get longer or stop finishing.

**A new version is released only if it passes more tasks than the unchanged model in the same test, without more cut-off answers.**

## Where you can help

| Task | You need |
|---|---|
| [Build small project bug-fix tasks](https://github.com/aryan0078/qwen4-coding-lab/issues/36) | No GPU |
| [Run or extend the "run it and fix it" test](https://github.com/aryan0078/qwen4-coding-lab/issues/37) | An endpoint or a consumer GPU |
| [Test public adapters at several strengths](https://github.com/aryan0078/qwen4-coding-lab/issues/35) | A GPU |
| [Train on the model's own good and bad answers](https://github.com/aryan0078/qwen4-coding-lab/issues/33) | A GPU |
| [Test masking the teacher's thinking](https://github.com/aryan0078/qwen4-coding-lab/issues/34) | A large GPU |

Found a mistake here, or have a result that disagrees? [Open an issue](https://github.com/aryan0078/qwen4-coding-lab/issues/new/choose). Results that show no gain are useful too.
