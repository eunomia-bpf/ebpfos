# Estimated capacity was presented as a system limit

Multiplying a measured per-object cost by a chosen memory budget does not establish the point where a concurrent system becomes unusable. Cache residency, reclaim, workload sharing and other bottlenecks can change the scaling behavior.

## What happened

The [July 11 concern record](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/25-给合作者-当前仓库方向技术担忧清单-2026-07-11.md), capacity sections (a)–(c), lists estimated failure points for copies, worktrees and VM branches, then explicitly says all those points and the ten-thousand-view operating point are extrapolations. It reports small 512-MB copy/dual-OverlayFS probes and an estimated per-mount metadata total while noting reclaimable slab is not a fixed capacity loss. The [July 8 FaaS explanation](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/20-通俗解释-FaaS与三重点与BranchFS与agent定位.md) distinguishes a proposed high-density operating point from a named deployed workload, although other paragraphs still predict that competing mechanisms will hit a wall. The review archive retains those author-reported mechanism constants but supplies no raw paths or full scaling sweep for these claims. This lane did not execute or independently confirm them.

## Root cause

Inference: local constants were projected linearly while dynamic cache/reclaim behavior and the complete resource budget were held implicit. A planned operating point then acquired the appearance of a demonstrated limit or production requirement.

## Options and trade-offs

Analytical estimates are cheap and useful for sizing an experiment when their assumptions and unmeasured region remain explicit. A matched concurrent sweep costs memory, machine time and setup but observes failure mode, reclaim and total work. Comparing against an actual shared baseline avoids assuming every view duplicates file data; declaring a desired scale can guide engineering without asserting an existing deployment. For today’s compiler, real whole-image/closure counts and retained stock failures fit P9; a projected resource limit supplies no verifier verdict or Linux equivalence. No historical estimate here establishes a throughput or latency advantage.

## Decision and rule location

The July 11 record explicitly withdrew unmeasured capacity limits as evidence and required measured separation points. [Design Performance, Measurement and P9](../design.md) owns present measurements; [AGENTS.md Execution evidence](../../AGENTS.md) owns actual observed execution. The historical scaling sweep and its capacity conclusions remain **open**, and are not product requirements.

## Notice it early

Label measured constants, computed estimates and observed failure points separately. Measure the strongest sharing baseline and actual resident/reclaimable resources before treating N times a local cost as an out-of-memory result.
