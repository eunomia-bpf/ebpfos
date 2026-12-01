# u-trust-origins-20261016

Recorded 2026-10-10 from `results/u-trust-origins-20261016`. Run date 2026-10-16 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/atomic-rcu-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/atomic-rcu-readback.md):

> Raw primary `results/u-trust-origins-20261016/`;compressed three guest archives,serial logs,source extracts and this reader/checks are retained under `results/wk-sched-compiler-refresh-20261016T211428Z/sched/atomic-rcu-readback/`. No canonical IR/BTF/image copy or new WK compiler/KVM/link call. The active scheduler221501 and BusyBox205113 predate this rule;their serial observers coalesce committed compiler changes after publication/retirement. Full827/1012 admission,closure and linked deltas remain pending. The frozen809/307/81 census,572 gap and primary cause table stay unchanged until that rerun completes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-trust-origins-20261016/poc-kvm-outcomes.json`: before[0].subprogram_verdicts[0].verdict=rejected
- `u-trust-origins-20261016/poc-kvm-outcomes.json`: before[0].failed_subprogram=add_wait_queue
- `u-trust-origins-20261016/wk-identity.json`: compiler.loop-counts.so=856218dbca33d781bde428d88391557d45ad555a3efeb9878fbb2bbf387f3bde
- `u-trust-origins-20261016/poc-kvm-outcomes.json`: before[0].admitted=false
- `u-trust-origins-20261016/poc-kvm-outcomes.json`: before[0].subprogram_verdicts[0].function=add_wait_queue
- `u-trust-origins-20261016/4063/induction-before/sites.tsv`: outcomes[190].status=field
- `u-trust-origins-20261016/4063/induction-before/sites.tsv`: outcomes[191].status=unresolved
- `u-trust-origins-20261016/4063/induction-before/sites.tsv`: outcomes[192].status=unresolved

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,726 regular files and read 826 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-trust-origins-20261016/induction-controls-final.csv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/induction-controls.csv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/atomic-controls-v2.csv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/atomic-controls.csv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/store-inspect.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/4254/induction-after/nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/4254/induction-before/nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-trust-origins-20261016/4333/induction-after/nullability.tsv: no unambiguous named header; cells retained by position, column meanings need review

51 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-trust-origins-20261016.001.csv](u-trust-origins-20261016.001.csv), [u-trust-origins-20261016.002.csv](u-trust-origins-20261016.002.csv), [u-trust-origins-20261016.003.csv](u-trust-origins-20261016.003.csv), [u-trust-origins-20261016.004.csv](u-trust-origins-20261016.004.csv), [u-trust-origins-20261016.005.csv](u-trust-origins-20261016.005.csv), [u-trust-origins-20261016.006.csv](u-trust-origins-20261016.006.csv), [u-trust-origins-20261016.007.csv](u-trust-origins-20261016.007.csv).
