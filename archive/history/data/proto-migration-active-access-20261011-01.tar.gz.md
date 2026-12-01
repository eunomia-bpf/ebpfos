# proto-migration-active-access-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-active-access-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-active-access/README.md](../../../experiments/proto/archive/runtime/migration-active-access/README.md):

> Analysis, summary, cases,
> states, actor reports, admission,
> attempts, maps, layouts,
> extended migration lesson
> and log-capacity recurrence.
> Compressed raw remains under `results/proto-migration-active-access-20261011-01/`
> and `results/proto-migration-active-access-20261011-02/`.

Recorded command/input/tool observations:

- `proto-migration-active-access-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-active-access-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-active-access-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-active-access-20261011-01/compiled/control.log.gz`: libbpf: prog 'component': BPF program load failed: -ENOSPC
- `proto-migration-active-access-20261011-01/compiled/control.log.gz`: libbpf: prog 'component': failed to load: -ENOSPC
- `proto-migration-active-access-20261011-01/compiled/kernel.log.gz`: [    0.787053] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-active-access-20261011-01/compiled/kernel.log.gz`: [    0.790174] busybox (69) used greatest stack depth: 13848 bytes left
- `proto-migration-active-access-20261011-01/compiled/kernel.log.gz`: [    0.794559] busybox (72) used greatest stack depth: 13840 bytes left
- `proto-migration-active-access-20261011-01/native/kernel.log.gz`: [    0.959491] busybox (72) used greatest stack depth: 13840 bytes left
- `proto-migration-active-access-20261011-01/native/kernel.log.gz`: [    0.977901] control (75) used greatest stack depth: 13656 bytes left
- `proto-migration-active-access-20261011-01/native/reports.csv.gz`: numeric.release_calls.count=128

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 55 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-active-access-20261011-01/compiled/base-0-0-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-active-access-20261011-01/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-migration-active-access-20261011-01.tar.gz.001.csv](proto-migration-active-access-20261011-01.tar.gz.001.csv).
