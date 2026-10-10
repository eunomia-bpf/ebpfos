# An unsuccessful search was mistaken for unavailable code

Failing to locate an implementation is weaker evidence than checking the implementation repository. It can misclassify public code while a different benchmark artifact really is unavailable.

## What happened

The June 30 [audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-deltafs-yolofs-agentfs-workload-audit.md) retained a YoloFS implementation-discovery gap. The July 1 [correction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-public-artifact-reproduction-update.md) found public filesystem main `684829ec5e8193e8560b52573b2575a347906d0e` and compat `f37d17583464e72793c63a31de17ca86e19262fe`, passed 288 unit tests on each and built the compat module. The July 2 [mounted run](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) passed 593 compat tests. July 3 [access probes](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-03-workload-inventory-and-reuse-decision.md) still received Repository not found for four agent/performance harness/result repositories. Raw roots are `results/reproduction/2026-07-01-official-workloads/yolofs/`, `results/reproduction/2026-07-02-official-workloads/yolofs-compat-e2e-vm/` and `results/reproduction/2026-07-03-official-workloads/yolofs-submodule-access-check/`; the July 1 report supplies its more specific paths.

The [July 23 search report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/research-literature-novelty-20260722T172955-0700/2026-07-23-search-report.md) provides a narrower access limitation: MesaFS metadata was verified through DOI 10.1145/3767295.3803573 and the official program, but the direct ACM PDF request returned HTTP 403. The report retained primary metadata only, with no local PDF claim, and left PDF/code access unavailable in that pass. A download refusal does not prove that the paper or its code does not exist; a metadata entry also does not mean the whole paper or artifact was read. This is the historical report’s access observation, not a fresh internet verification.

## Root cause

Inference: source discovery was incomplete and implementation availability was conflated with benchmark availability. The correction and distinct failed access probes are observed; private/deleted/nonexistent repository status cannot be distinguished from this access error alone.

## Options and trade-offs

Inspecting linked repositories and branches costs little and preserves the true implementation boundary. A source-derived replacement workload can be useful but must retain that adaptation label. Waiting for unavailable original harnesses costs time and supplies no result. Public unit/module/mounted tests establish only their actual Linux workload scope, not stock admission of this project or original benchmark performance.

## Decision and rule location

The no-public-code conclusion was corrected; original benchmark access remained open historically. [AGENTS.md Execution evidence](../../AGENTS.md) owns truthful scope and [design Measurement](../design.md) owns actual source-level oracles.

## Notice it early

Separate source, branch, build, mounted execution, benchmark harness and result availability. Record failed discovery as a search limitation until a direct repository check supports a stronger claim.
