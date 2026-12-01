# rt-cold-choice-20261016-01

Recorded 2026-10-10 from `results/rt-cold-choice-20261016-01`. Run date 2026-10-16 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/cold-choice-readback.md](../../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/cold-choice-readback.md):

> Primary b493de097,raw `results/rt-cold-choice-20261016-01/`. The actual frozen RT execution image/compiler,normal prototype/context/entry checks,historical2048-versus-upstream256 cap and budgets stay unchanged. Old suspended graphs remain retained;complete drain/reclamation,effect undo and layout migration remain open. EV281 coverage and two filesystem prices and separate UART selection retain their own scopes. The current WK572-name gap and809/307/81 census do not change.

Recorded command/input/tool observations:

- `rt-cold-choice-20261016-01/before-build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/cold-choice/source/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/cold-choice/offered.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o", "--authorit
- `rt-cold-choice-20261016-01/before-build-command.json.gz`: {"capacity": 283}
- `rt-cold-choice-20261016-01/build-command.json.gz`: {"argv": ["python3", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/cold-choice/corrected/experiments/rt-live/entry_build.py", "--sites", "/workspaces/repository/.build/rt-whole-scheduler-20261016-01/cold-choice/offered.json", "--sdk", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/kernel-source", "--libbpf", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a", "--authority", "/workspaces/repository/.build/rt-scheduler-frontier-20261015-07/tools/field_authority.o", "--authority-lo

Observed results (source statements, including failed attempts):

- `rt-cold-choice-20261016-01/before-code-reader.log.gz`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/rt-cold-choice-20261016-01/before-code/kvm/compiled/sched_domains_mutex_unlock-first.exports.csv.gz'
- `rt-cold-choice-20261016-01/before/compiled/controller.log.gz`: libbpf: prog '__wk_load_component': BPF program load failed: -EINVAL
- `rt-cold-choice-20261016-01/retirement.json.gz`: retained_count=847
- `rt-cold-choice-20261016-01/baseline.json.gz`: [0].status=emitted
- `rt-cold-choice-20261016-01/baseline.json.gz`: [0].site.status=prepared
- `rt-cold-choice-20261016-01/kvm/native/summary.json.gz`: update_admitted=0
- `rt-cold-choice-20261016-01/kvm/native/summary.json.gz`: update_load_failures=0
- `rt-cold-choice-20261016-01/kvm/native/summary.json.gz`: update_cold_failures=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,308 regular files and read 1,809 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-cold-choice-20261016-01/before-build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-cold-choice-20261016-01/build-command.json.gz: JSON parsing failed; preserved diagnostic lines only
- rt-cold-choice-20261016-01/before/compiled/fd-limits.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-cold-choice-20261016-01/before/compiled/updates.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-cold-choice-20261016-01/before/compiled/progress.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-cold-choice-20261016-01/before/compiled/journal.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-cold-choice-20261016-01/legacy-readers/rt-second-arrival-20261016-01/extract/entry-bytes.csv: no unambiguous named header; cells retained by position, column meanings need review
- rt-cold-choice-20261016-01/legacy-readers/rt-second-arrival-20261016-01/extract/progress.csv: no unambiguous named header; cells retained by position, column meanings need review

28 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-cold-choice-20261016-01.001.csv](rt-cold-choice-20261016-01.001.csv), [rt-cold-choice-20261016-01.002.csv](rt-cold-choice-20261016-01.002.csv), [rt-cold-choice-20261016-01.003.csv](rt-cold-choice-20261016-01.003.csv), [rt-cold-choice-20261016-01.004.csv](rt-cold-choice-20261016-01.004.csv), [rt-cold-choice-20261016-01.005.csv](rt-cold-choice-20261016-01.005.csv), [rt-cold-choice-20261016-01.006.csv](rt-cold-choice-20261016-01.006.csv), [rt-cold-choice-20261016-01.007.csv](rt-cold-choice-20261016-01.007.csv), [rt-cold-choice-20261016-01.008.csv](rt-cold-choice-20261016-01.008.csv), [rt-cold-choice-20261016-01.009.csv](rt-cold-choice-20261016-01.009.csv), [rt-cold-choice-20261016-01.010.csv](rt-cold-choice-20261016-01.010.csv), [rt-cold-choice-20261016-01.011.csv](rt-cold-choice-20261016-01.011.csv).
