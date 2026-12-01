# rt-admitted-refresh-20261016-01

Recorded 2026-10-10 from `results/rt-admitted-refresh-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-runtime-progress-20261015/admitted-refresh-readback.md](../../../docs/history/wk-runs/wk-runtime-progress-20261015/admitted-refresh-readback.md):

> Primary3d8c71a54,raw `results/rt-admitted-refresh-20261016-01/`. WK reparses manifests,commands,journals,4506 entry receipts,all68 arrival verifier logs and workload blocks. Compressed exact metadata/logs,source extracts and executed reader/checks remain under `results/wk-sched-compiler-refresh-20261016T211428Z/sched/admitted-refresh-readback/`. This analysis and four adjacent CSVs cover the addition. Canonical IR/BTF/images are borrowed,never copied;0 new WK compiler/KVM/link/timing calls. The linked gap drops572→571;the complete census stays809 compiled/307 own/81 closed.

Recorded command/input/tool observations:

- `rt-admitted-refresh-20261016-01/prepare-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/source/experiments/rt-live/ondemand_prepare.py", "--manifest", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/manifest.json.gz", "--units", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/units", "--source-btf", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/source-producer/vmlinux", "--image", "/workspaces/repository/results/rt-catalog8459-202
- `rt-admitted-refresh-20261016-01/prepare-command.json.gz`: {"requested": 17, "emitted": 17, "compiled": 0, "native": 0}
- `rt-admitted-refresh-20261016-01/kvm/failure/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-admitted-refresh-20261016-01/selection.json.gz`: [0].failed_subprogram=
- `rt-admitted-refresh-20261016-01/selection.json.gz`: [0].runtime_failed_subprogram=
- `rt-admitted-refresh-20261016-01/inputs-identity.json.gz`: selection_count=17
- `rt-admitted-refresh-20261016-01/retirement.json.gz`: retained_count=850
- `rt-admitted-refresh-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-admitted-refresh-20261016-01/prepare/3880/component/entry-sites.json.gz`: entries[0].status=prepared
- `rt-admitted-refresh-20261016-01/prepare/3880/component/publication-contracts-0.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/tools/publication-current.so", "-passes=ebpfos-btf-publication-arguments,verify", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/prepare/3880/component/private-library-0.bc", "-o", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/prepare/3880/component/component-contracts-0.bc"], "rc": 0}
- `rt-admitted-refresh-20261016-01/prepare/3880/component/register-entries-0.log.gz`: {"argv": ["/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/tools/register-entry", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/prepare/3880/component/component-0.bc", "/workspaces/repository/results/rt-catalog8459-20261016-01/execution-image/vmlinux", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/prepare/3880/component/register-members-0", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refresh/prepare/3880/component/register-library-0.bc", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/admitted-refr

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4,173 regular files and read 1,782 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-admitted-refresh-20261016-01/prepare-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-admitted-refresh-20261016-01/kvm/failure/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admitted-refresh-20261016-01/kvm/failure/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admitted-refresh-20261016-01/kvm/failure/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admitted-refresh-20261016-01/kvm/failure/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admitted-refresh-20261016-01/kvm/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admitted-refresh-20261016-01/kvm/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-admitted-refresh-20261016-01/kvm/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-admitted-refresh-20261016-01.001.csv](rt-admitted-refresh-20261016-01.001.csv), [rt-admitted-refresh-20261016-01.002.csv](rt-admitted-refresh-20261016-01.002.csv), [rt-admitted-refresh-20261016-01.003.csv](rt-admitted-refresh-20261016-01.003.csv), [rt-admitted-refresh-20261016-01.004.csv](rt-admitted-refresh-20261016-01.004.csv), [rt-admitted-refresh-20261016-01.005.csv](rt-admitted-refresh-20261016-01.005.csv), [rt-admitted-refresh-20261016-01.006.csv](rt-admitted-refresh-20261016-01.006.csv), [rt-admitted-refresh-20261016-01.007.csv](rt-admitted-refresh-20261016-01.007.csv), [rt-admitted-refresh-20261016-01.008.csv](rt-admitted-refresh-20261016-01.008.csv).
