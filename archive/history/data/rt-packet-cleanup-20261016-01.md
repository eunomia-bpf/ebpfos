# rt-packet-cleanup-20261016-01

Recorded 2026-10-10 from `results/rt-packet-cleanup-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-runtime-progress-20261015/rt276-readback.md](../../../docs/history/wk-runs/wk-runtime-progress-20261015/rt276-readback.md):

> This is committed source-table/manifest consistency readback, not a new WK KVM run or independent machine-byte replay. Actual source raw is `results/rt-packet-cleanup-20261016-01/`; WK raw `results/wk-btf-storage-rebase-20261016T123922Z/rt276-source-readback.json.gz` retains nine consumed tables, manifest projection, reader and controls. Additional WK compilation, admissions, original execution and timing counts are0.

Recorded command/input/tool observations:

- `rt-packet-cleanup-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-packet-cleanup-20261016-01/kvm/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `rt-packet-cleanup-20261016-01/kvm/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-packet-cleanup-20261016-01/controls/summary.json`: failures=0
- `rt-packet-cleanup-20261016-01/kvm/failure/summary.json.gz`: load_failures=0
- `rt-packet-cleanup-20261016-01/retirement.json.gz`: retained_count=832
- `rt-packet-cleanup-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-packet-cleanup-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-packet-cleanup-20261016-01/kvm/native/summary.json.gz`: injected_failure=false
- `rt-packet-cleanup-20261016-01/artifacts/entity_eligible/native-abi.json`: functions[0].status=compatible
- `rt-packet-cleanup-20261016-01/artifacts/entity_eligible/entry-sites.json`: entries[0].status=prepared

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,322 regular files and read 1,168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-packet-cleanup-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/native/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-packet-cleanup-20261016-01/kvm/native/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-packet-cleanup-20261016-01.001.csv](rt-packet-cleanup-20261016-01.001.csv), [rt-packet-cleanup-20261016-01.002.csv](rt-packet-cleanup-20261016-01.002.csv), [rt-packet-cleanup-20261016-01.003.csv](rt-packet-cleanup-20261016-01.003.csv), [rt-packet-cleanup-20261016-01.004.csv](rt-packet-cleanup-20261016-01.004.csv), [rt-packet-cleanup-20261016-01.005.csv](rt-packet-cleanup-20261016-01.005.csv), [rt-packet-cleanup-20261016-01.006.csv](rt-packet-cleanup-20261016-01.006.csv), [rt-packet-cleanup-20261016-01.007.csv](rt-packet-cleanup-20261016-01.007.csv).
