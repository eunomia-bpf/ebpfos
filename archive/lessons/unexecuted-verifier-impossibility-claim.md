# A complexity concern became an untested verifier impossibility claim

Knowing that the stock BPF verifier has limits does not establish that a whole class of OS operations is impossible. A review must distinguish an unavailable hook operation, a particular rejected program and a general lower-bound claim.

## What happened

The [July 11 concern record](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/25-给合作者-当前仓库方向技术担忧清单-2026-07-11.md), rich-action discussion, uses an approximately million-instruction limit to say content scanning, regular expressions and even wildcard matching cannot fit, then suggests the useful rich-action set may be empty. It supplies no BPF object, stock verifier identity, log or load result for those examples. The [reconsideration](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/12-合作者反驳后的重审-框架之争.md) retains a broad rich-action/verifier judgment while changing the research framing. These statements are historical arguments, not observed stock rejections or an impossibility proof. The separate [successor frontier](../history/lessons/successor-verifier-frontier.md) records actual later limits and failures; those do not retroactively validate these unexecuted examples.

## Root cause

Inference: aggregate workload complexity, program length, verification effort, entry-context restrictions and missing operation interfaces were combined into a single verifier-capability claim. The retained review did not isolate which constraint applied to a concrete program.

## Options and trade-offs

A bounded real program with actual inputs, entry context and stock log can identify a specific barrier at compiler/experiment cost. A source-level argument can identify a missing hook operation without claiming an instruction-count theorem. Declaring a hypothesis and retaining it untested is inexpensive and honest. Arbitrary loop caps, deleting effects, moving to a private verifier or raising budgets change the question and do not satisfy today’s Linux/stock requirements. Compiling real Linux idioms with a sound generic lowering fits P2–P4; neither a count estimate nor a user-space alternative establishes stock acceptance, execution or speed.

## Decision and rule location

The blanket historical judgment is unverified in the retained record and remains **open** as a diagnosis, not a current architectural restriction. [AGENTS.md Safety invariant](../../AGENTS.md) fixes unchanged stock semantics and limits; [Design Compilation/P3/P4](../../docs/design.md) owns real faithful lowerings and their proof arguments. Today’s rules do not authorize changing the checker to test this hypothesis.

## Notice it early

Ask for the exact source operation, entry type, generated program and first raw stock failure. Count static code and processed verification work separately; label a missing experiment or interface as such before declaring the operation impossible.
