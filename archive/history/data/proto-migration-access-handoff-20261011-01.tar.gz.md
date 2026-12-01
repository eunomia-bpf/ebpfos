# proto-migration-access-handoff-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-access-handoff-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-access-handoff/README.md](../../../experiments/proto/archive/runtime/migration-access-handoff/README.md):

> Analysis, cases, stages,
> summary, admission, attempts,
> maps, layouts and the existing
> lesson.
> Compressed evidence remains under
> `results/proto-migration-access-handoff-20261011-01/` and `-02/`.
> The first native guest finished every trial but an incorrect expected entry
> count flagged 48 cases. Correcting only that controller check produced the
> same native history; no BPF bytes changed. Final guests and extraction pass.

Recorded command/input/tool observations:

- `proto-migration-access-handoff-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-access-handoff-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-access-handoff-20261011-01/failure.log.gz`: raise RuntimeError(mode + ' controller failed')
- `proto-migration-access-handoff-20261011-01/failure.log.gz`: RuntimeError: native controller failed
- `proto-migration-access-handoff-20261011-01/native-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-migration-access-handoff-20261011-01/native-serial.log.gz`: PROTO_RESULTS_END
- `proto-migration-access-handoff-20261011-01/native/kernel.log.gz`: [    1.698965] kwatchdog (68) used greatest stack depth: 15176 bytes left
- `proto-migration-access-handoff-20261011-01/native/kernel.log.gz`: [    1.798373] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-access-handoff-20261011-01/native/kernel.log.gz`: [    1.812117] busybox (69) used greatest stack depth: 13848 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 37 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-access-handoff-20261011-01/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-migration-access-handoff-20261011-01.tar.gz.001.csv](proto-migration-access-handoff-20261011-01.tar.gz.001.csv).
