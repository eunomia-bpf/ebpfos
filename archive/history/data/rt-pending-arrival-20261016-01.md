# rt-pending-arrival-20261016-01

Recorded 2026-10-10 from `results/rt-pending-arrival-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/pending-arrival-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/pending-arrival-readback.md):

> Primary feature913857f2a,raw `results/rt-pending-arrival-20261016-01/`. Actual frozen RT image6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481,LLVM18.1.3 source/manager BPFv4/v3,older contracts and historical2048-versus-upstream256 subprogram cap remain distinct from current WK images. No kernel/verifier/JIT/budget change. Suspended old graphs remain retained;drain/reclamation,effect undo and layout migration remain open. WK572-name gap and809/307/81 census are unchanged.

Recorded command/input/tool observations:

- `rt-pending-arrival-20261016-01/before-build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/pending-arrival/source/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/pending-arrival/offered.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o",
- `rt-pending-arrival-20261016-01/before-build-command.json.gz`: {"capacity": 281}
- `rt-pending-arrival-20261016-01/build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/pending-arrival/corrected/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/pending-arrival/offered.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o", "--

Observed results (source statements, including failed attempts):

- `rt-pending-arrival-20261016-01/before/compiled/summary.json.gz`: load_failures=0
- `rt-pending-arrival-20261016-01/before/compiled/summary.json.gz`: cold_failures=0
- `rt-pending-arrival-20261016-01/retirement.json.gz`: retained_count=847
- `rt-pending-arrival-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-pending-arrival-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-pending-arrival-20261016-01/kvm/native/summary.json.gz`: update_admitted=0
- `rt-pending-arrival-20261016-01/kvm/native/summary.json.gz`: update_load_failures=0
- `rt-pending-arrival-20261016-01/kvm/native/summary.json.gz`: update_cold_failures=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,234 regular files and read 1,792 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-pending-arrival-20261016-01/before-build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-pending-arrival-20261016-01/build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-pending-arrival-20261016-01/before/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pending-arrival-20261016-01/before/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pending-arrival-20261016-01/before/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pending-arrival-20261016-01/before/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-pending-arrival-20261016-01/legacy-reader/extract/entry-bytes.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-pending-arrival-20261016-01/legacy-reader/extract/offer-receipts.csv: no unambiguous named header; cells retained by position, column meanings need review

24 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-pending-arrival-20261016-01.001.csv](rt-pending-arrival-20261016-01.001.csv), [rt-pending-arrival-20261016-01.002.csv](rt-pending-arrival-20261016-01.002.csv), [rt-pending-arrival-20261016-01.003.csv](rt-pending-arrival-20261016-01.003.csv), [rt-pending-arrival-20261016-01.004.csv](rt-pending-arrival-20261016-01.004.csv), [rt-pending-arrival-20261016-01.005.csv](rt-pending-arrival-20261016-01.005.csv), [rt-pending-arrival-20261016-01.006.csv](rt-pending-arrival-20261016-01.006.csv), [rt-pending-arrival-20261016-01.007.csv](rt-pending-arrival-20261016-01.007.csv), [rt-pending-arrival-20261016-01.008.csv](rt-pending-arrival-20261016-01.008.csv), [rt-pending-arrival-20261016-01.009.csv](rt-pending-arrival-20261016-01.009.csv), [rt-pending-arrival-20261016-01.010.csv](rt-pending-arrival-20261016-01.010.csv).
