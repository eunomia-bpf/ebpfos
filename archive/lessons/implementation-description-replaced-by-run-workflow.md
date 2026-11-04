# Run workflow displaced the implementation description

A description of builds, checks and result storage can occupy the space where a reader needs to understand the actual compiler or kernel mechanism. Those procedures do not explain where a hook executes, what an ABI carries or how the source behavior is preserved.

## What happened

The 2026-07-10 [macro review](https://github.com/eunomia-bpf/ebpfos/blob/54e1e038/docs/tmp/2026-07-10-iter-refine-writing-round-0-macro-structure.md) found Implementation describing validation discipline and Make workflow instead of implementation structure. It added kernel attachment placement, BPF ABI/attachment and loading/failure subsections. The [micro review](https://github.com/eunomia-bpf/ebpfos/blob/54e1e038/docs/tmp/2026-07-10-iter-refine-writing-round-1-micro-structure.md) moved remaining KVM/raw-evidence text into evaluation setup. A later [July 14 review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0002-20260713T004618-0700/02-write-gate/iter-refine-writing-20260714T143346-0700/round-1-micro-structure.md) again narrowed Implementation to VFS call sites, ABI, attachment, map setup and validation. These records establish a repeated explanatory defect, not a new implemented feature.

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), implementation-description concern 6, found registered lower paths repeatedly mentioned without saying who registers them, through which interface, with what privilege or lifetime. It identifies a temporary debugfs control and the O_PATH/path_get design contract as the missing explanation. The target registry is part of the mechanism’s actual responsibility and cost; describing only the BPF callback omits it. Explaining registration and ownership costs documentation effort, not a new implementation, security guarantee or measured performance gain. Today the compiler/runtime must carry actual typed objects and lifetimes rather than rely on the adjective registered.

## Root cause

Inference: the experiment procedure was easier to enumerate than the causal path through the implementation, so it became a substitute for describing that path.

## Options and trade-offs

Keeping workflow beside every feature makes reproduction commands easy to find but duplicates procedures and obscures source-to-effect reasoning. Describing the actual implementation path and linking its evidence costs editorial effort and makes omissions reviewable. Omitting execution evidence entirely would also weaken the account. Today’s LLVM passes, source types, libbpf calls and stock verifier outcomes need clear relationships; Python orchestration cannot stand in for the product compiler. Reorganization changes neither Linux behavior nor admission or performance.

## Decision and rule location

The historical paper moved procedures to evaluation and restored mechanism descriptions. [Design](../../docs/design.md) owns product architecture and [implementation](../../docs/implementation.md) current work; [AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) owns distinct records and real execution claims. The communication defect was corrected; product completeness must still be demonstrated.

## Notice it early

Follow one source operation through the compiler, emitted program and runtime call. If the text reaches only a Make target or result directory, add the missing mechanism and cite the observed stage separately.
