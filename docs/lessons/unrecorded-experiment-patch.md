# Dirty status did not preserve an experimental implementation

A commit plus a list of modified filenames does not reconstruct the code used in an experiment. Without its actual patch, a transient result may remain useful negative evidence while being impossible to reproduce exactly.

## What happened

The 2026-06-15 [RCU trial’s reproducibility section](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-rcu-pass-fastpath-negative-result.md) explicitly states that neither dirty-kernel PoC patch was retained. Kernel status captured fs/namei.c as changed; both fast paths were then withdrawn. The report therefore limits their use to negative engineering evidence and claim narrowing. Raw `results/phase1/20260615T-kvm-bench-rcu-pass-batch64-v1/kernel-repo-status.txt` and the corresponding unlazy run.

The June 17 [artifact audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-17-c7-artifact-reproducibility-audit.md) sharpened the distinction: all 17 declared paper inputs were packaged and LaTeX replay passed, while the main checkout had 208 dirty entries and the kernel four. A complete clean-checkout experiment replay was explicitly unexecuted, so the C7 claim stayed unsupported. Raw: `results/eval-osdi/paper/20260617T-eval-c7-artifact-audit-v11/artifact-audit/`. Packaging the rendered paper reproduced that artifact, not all transient source changes behind its measurements. The proper remedy is retaining the actual experiment source and running the claimed replay, rather than treating a dirty-file count as either proof or a blanket prohibition on diagnostics.

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), implementation concern 1, found a related source-publication gap: the parent gitlink still selected kernel `9f6695adf2370c511374a74a07305f6ba1bb9299`, while the new HIDE/SELECT_TARGET experiments depended on kernel code reported to exist only in a shared-machine worktree. The [parent snapshot](https://github.com/eunomia-bpf/ebpfos/commit/179e642a) independently records that gitlink; this lane cannot inspect that old kernel object in the current pinned submodule. The review’s assertion about the uncommitted implementation and missing raw results remains an attributed historical audit finding, not proof that the source was subsequently lost. Publishing policy headers and tests does not publish their kernel implementation. The reported remedy was kernel commit/push followed by the parent gitlink, exactly the order now owned by AGENTS.md; no additional provenance gate repairs absent source.

## Root cause

The experiment retained file-level status but omitted the transient source contents; this limitation is directly stated by its author.

## Options and trade-offs

Committing a verified step preserves source cheaply and fits the shared-checkout workflow. Capturing the actual owned patch can preserve a diagnostic without staging another agent’s work. Blanket clean-tree gates obstruct useful diagnostics and do not reconstruct missing code. Rebuilding a lost experiment costs effort and may change timing; old results cannot become stock-admission or Linux-equivalence evidence by adding labels.

## Decision and rule location

[AGENTS.md Git workflow and Safety invariant](../../AGENTS.md) owns explicit verified commits and honest claims; [design Measurement](../design.md) keeps actual source/execution subjects. The missing historical patches remain unavailable; the retired result stays bounded negative evidence.

## Notice it early

Before changing or removing a diagnostic implementation, retain its exact owned diff or committed source and raw output. Verify that the recorded evidence can reconstruct the tested code.
