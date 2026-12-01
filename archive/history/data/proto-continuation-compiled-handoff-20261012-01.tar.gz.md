# proto-continuation-compiled-handoff-20261012-01.tar.gz

Recorded 2026-10-10 from `results/proto-continuation-compiled-handoff-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/continuation-compiled-handoff/README.md](../../../experiments/proto/archive/loops/continuation-compiled-handoff/README.md):

> Analysis, compiler measurements,
> execution counts, separate-entry cases,
> combined-entry cases, Linux controls,
> actual BTF fields, map allocations and
> attempt.
> Compressed raw: `results/proto-continuation-compiled-handoff-20261012-01/`.

Recorded command/input/tool observations:

- `proto-continuation-compiled-handoff-20261012-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-continuation-compiled-handoff-20261012-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-continuation-compiled-handoff-20261012-01/ir-616.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !6, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `proto-continuation-compiled-handoff-20261012-01/compiled/control.log.gz`: libbpf: object '601': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-continuation-compiled-handoff-20261012-01/compiled/control.log.gz`: libbpf: object '616': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-continuation-compiled-handoff-20261012-01/verification.log.gz`: Frozen successful compiler/controller/report sources match publication files. All CSVs below 1 MB. Native and compiled controllers return zero; full stream, pointer, handoff, selector and invalidation comparisons pass.
- `proto-continuation-compiled-handoff-20261012-01/compiled/601-verifier.log.gz`: processed 256 insns (limit 1000000) max_states_per_insn 2 total_states 20 peak_states 20 mark_read 0
- `proto-continuation-compiled-handoff-20261012-01/compiled/601-joined-verifier.log.gz`: processed 403 insns (limit 1000000) max_states_per_insn 2 total_states 31 peak_states 31 mark_read 0
- `proto-continuation-compiled-handoff-20261012-01/ir-601.log.gz`: !402851 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !398464, file: !95, line: 100, baseType: !402852, size: 64, offset: 128)
- `proto-continuation-compiled-handoff-20261012-01/ir-601.log.gz`: !404619 = !DIDerivedType(tag: DW_TAG_member, name: "timeout", scope: !404616, file: !905, line: 625, baseType: !223, size: 64, offset: 128)
- `proto-continuation-compiled-handoff-20261012-01/ir-601.log.gz`: !406409 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 90 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-continuation-compiled-handoff-20261012-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-continuation-compiled-handoff-20261012-01.tar.gz.001.csv](proto-continuation-compiled-handoff-20261012-01.tar.gz.001.csv), [proto-continuation-compiled-handoff-20261012-01.tar.gz.002.csv](proto-continuation-compiled-handoff-20261012-01.tar.gz.002.csv), [proto-continuation-compiled-handoff-20261012-01.tar.gz.003.csv](proto-continuation-compiled-handoff-20261012-01.tar.gz.003.csv), [proto-continuation-compiled-handoff-20261012-01.tar.gz.004.csv](proto-continuation-compiled-handoff-20261012-01.tar.gz.004.csv).
