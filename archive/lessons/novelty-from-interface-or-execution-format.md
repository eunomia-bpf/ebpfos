# Existing component interfaces were mistaken for the research gap

A typed component interface or a change of execution format does not establish a new live operating-system replacement result. Existing systems may already cover the proposed mechanism while the difficult Linux ownership and compilation obligations remain unimplemented.

## What happened

The 2026-08-15 [claim-boundary survey](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/literature-20260815T020016-0700/00-claim-boundary-and-search-tree.md) and [coverage verdict](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0001-20260815T014618-0700/literature-20260815T020016-0700/03-coverage-verdict-and-experiment-handoff.md) rated the first two claims high overlap risk and separated prior interface/update mechanisms from the proposed conjunction. The [assembly/component audit](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/bootstrap/step-0002-20260815T132002-0700/literature-20260815T144404-0700/wasm-ebpf-assembly-audit.md) likewise treated the WebAssembly analogy as interface inspiration. These are the historical reviewers’ findings; this collection makes no fresh exhaustive novelty claim.

On 2026-10-06, the initial capability ranking c2a9fc61 placed compatible per-tenant subsystem versions fifth, with novelty score four. At 23:52 UTC, 5fe6b430 integrated the other research lanes: its DynAMOS comparison reduced that score to three and placed the capability seventh. The review also separated existing Linux code/data updates, dynamic debloating and online specialization from automatic admission and complete live-state retirement. At 23:57 UTC, bff13f3c added the proof-carrying packet-filter precedent to avoid treating static access restrictions without runtime checks as an invention. It kept VEP's separate checker and BCF's verifier augmentation distinct from required stock admission, and said the pipe proposal had no confirmed complete subsystem admission. These are dated comparison/proposal corrections, not executed eBPFOS capability results or a new literature survey by this lane. [Whole initial ranking](https://github.com/eunomia-bpf/ebpfos/blob/c2a9fc61529120de31bf02b73a07c2d00aa6721a/docs/related-work/new-capabilities.md), [ranking correction](https://github.com/eunomia-bpf/ebpfos/commit/5fe6b43044e9d593692cc4c1949b99aa462fa433), [final era comparison](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md).

## Root cause

Inference: mechanism labels and an ambitious endpoint were easier to present than a completed source compiler, a real state transfer and evidence for the claimed scope.

## Options and trade-offs

Reusing established interfaces reduces engineering effort and clarifies comparison. Rebuilding them adds work without establishing Linux fidelity or stock admission. A narrow manual demonstration helps diagnose protocols but cannot replace the source compiler or full ownership obligations. Today’s stock-admitted Linux compilation plus compiled replacement remains demanding; any performance or novelty claim needs its own matched evidence.

The October alternatives make this concrete: an established native specialization mechanism can demonstrate adaptation with less compiler effort, but supplies no admission of unchanged Linux as eBPF. A separate proof checker or verifier refinement can establish its own verification result, but cannot replace this project's admission requirement. A useful current comparison must retain unchanged-source compilation, complete typed dependencies and live-object behavior together, then measure same-source Linux performance separately; borrowing a prior system's throughput or downtime would not close those obligations. [Historical comparison and proposed measurements](https://github.com/eunomia-bpf/ebpfos/blob/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de/docs/related-work/new-capabilities.md), [current Design P1–P6 and Verification](../../docs/design.md).

## Decision and rule location

[Design Goal and What is proven](../../docs/design.md) owns the present product and proof targets. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) prevents format changes or bounded demonstrations from becoming completion claims. The historical framing was corrected; product completion remains open.

## Notice it early

State the behavior and source being preserved before naming the mechanism. Ask which result existing interfaces already supply and which concrete compiler/runtime obligation the experiment actually closes.

Check direct precedents before assigning capability scores, and mark proposed demonstrations beside actual closure admission. Keep source annotations, alternative checkers and verifier augmentation visible in the comparison rather than calling each static verification result stock admission. [October correction](https://github.com/eunomia-bpf/ebpfos/commit/bff13f3c43ca05cbccd1d5fef8cd90b2cfabe7de).
