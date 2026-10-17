# Corrected sleeping pipe write resumes across ring changes

Recorded from `results/px1-sleeping-pipe-ring-resize-20261010b/`. Native GCC/G++ 13.3, GNU ld 2.42 and QEMU 8.2.2 use existing Linux 7.1.8-b809cfaaf37b-dirty #63 in four-vCPU/512-MiB KVM. [Commands](px1-sleeping-pipe-ring-resize-20261010b.commands.csv) retain setup. The probe's permanent worker-finished notification now uses `complete_all`, followed by an actual worker join. The [completion-token lesson](../../lessons/px1-completion-token-second-wait.md) separates this private observation repair from Linux pipe synchronization and from the failed first run.

[Cases](px1-sleeping-pipe-ring-resize-20261010b.cases.csv) retain full pipes with either client-prefilled pages or a prefix already written by the original worker, rejected shrink, same-capacity ring replacement and growth. Rejected/same-size paths preserve the original sleeping wait entry until a read frees a slot; growth lets the same write finish before any reader drain. Same-size replacement records an extra voluntary switch consistent with wake/recheck, not an instrumented callback count. Queued pages, methods, accounting and saved live identities retain their own scope.

Each worker enters and returns from one requested write; full prefix/tail histories and EOF checks pass. The observer holds native locks, adds no page references and compares saved addresses only while objects remain owned. Serial reconstruction removes only the exact recorded TSC-skew notices, preserving their fragments in the CSV and raw. MONOTONIC/ktime windows retain intentional holds and scheduling; they establish neither TSC accuracy nor isolated resize/switch latency.

Current assessment: the [completed producer](../../../experiments/proto/archive/process-versions/sleeping-pipe-ring-resize/analysis.md) and [ring-resize lesson](../../lessons/px1-sleeping-pipe-ring-resize.md) show a native entered write can reread live child-array state after its wait without restarting its completed prefix. The parent layout and resident code version remain fixed. This supplies no BTF migration, verified wait reconstruction, arbitrary writer concurrency, code retirement or eBPF replacement. Native wake effects are not undone merely by retaining queued data.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
