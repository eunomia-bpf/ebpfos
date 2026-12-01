# A review judged an extension interface as a different research goal

A review can reject an OS extension interface for failing to be a unique application or an end-to-end acceleration, even though those are different proposed goals. Changing the assessment target leaves real implementation debts unresolved while producing an unsupported global verdict.

## What happened

The [undated reconsideration committed July 18](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/12-合作者反驳后的重审-框架之争.md), sections on earlier errors and revised judgments, explicitly withdraws conclusions that treated cheap selection actions or a small application time fraction as fatal to an extension-interface proposal. It says the earlier review chain had never assessed the collaborator’s proposed interface scope. It also keeps missing implementation, real workload evidence and RCU-path cost as concrete debts, and states that its revised favorable verdict ran no new experiment. The [July 11 concern record](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/25-给合作者-当前仓库方向技术担忧清单-2026-07-11.md) later separates capacity/capability claims from end-to-end speed. These are historical reviewer corrections, not a new claim about what a conference must accept. The undated reconsideration was committed in [3022791a](https://github.com/eunomia-bpf/ebpfos/commit/3022791a), July 18.

## Root cause

The retained author identifies a mismatch between the object being evaluated and the criteria used. Inference: a verdict label collapsed goal fit, prior-art comparison and missing evidence into one conclusion.

## Options and trade-offs

Assess the declared interface, implemented operations and proof scope directly, at careful review effort. End-to-end timing is essential for an end-to-end performance claim but need not be substituted for an interface capability test. Conversely, renaming a goal does not repair missing code, poor costs or source-semantic gaps. Rejecting or narrowing a goal is a legitimate maintainer decision when explicit; silently imposing a different one loses fidelity to the task. Today P1–P9 form a conjunction: local compiler or stock-admission success cannot replace complete Linux behavior, runtime replacement or measured performance. The historical review supplied no evidence of that conjunction.

## Decision and rule location

The reviewer withdrew the mismatched judgments and retained the execution debts. [Design Goal and requirement table](../../docs/design.md) owns today’s objective; [implementation.md](../../docs/implementation.md) owns remaining work; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns their single authoritative placement. Earlier review verdicts are history, not current release gates.

## Notice it early

Before a verdict, state the exact claim and which observation would support or refute it. Distinguish source coverage, capability, stock safety, runtime correctness and speed; keep every unexecuted obligation visible when wording changes.
