# proto-entry-object-reference-20261011-07.tar.gz

Recorded 2026-10-10 from `results/proto-entry-object-reference-20261011-07.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/entry-object-reference/analysis.md](../../../experiments/proto/archive/runtime/entry-object-reference/analysis.md):

> | Raw directory | What was measured |
> |---|---|
> | `results/proto-entry-object-reference-20261011-01/` | Host module build stops on four misleading-indentation warnings; no guest. |
> | `results/proto-entry-object-reference-20261011-02/` | Native passes; compiled rejects calls under the image's tracing filter and the C++ map's local linkage. |
> | `results/proto-entry-object-reference-20261011-03/` | Native passes; typed tracepoint still hits that filter. The field annotation is absent from emitted BTF; the admission-only negative also has invalid BTF. |
> | `results/proto-entry-object-reference-20261011-04/` | Native first publication hits the ten-second pause timeout: 127 completed calls, one correct closed-gate rejection. Compiled boot not started. Initial host tag check disproves the assumption that C++ cannot emit this tag. |
> | `results/proto-entry-object-reference-20261011-05/` | Native first publication similarly hits the extended 60-second timeout. TC calls are available, but BTF load returns `-ENOENT` from a private/module type-name collision; the subsequently untyped slot fails ownership checking. |
> | `results/proto-entry-object-reference-20261011-06/` | Distinct native type name and disabled probe optimization restore the native run. The combined BPF body rejects its pointer join; the unreleased-reference negative now rejects for ownership. |
> | `results/proto-entry-object-reference-20261011-07/` | Both fixed-order fixtures and native pass all functional cases, but the internal drop-function probe records zero drops because that body was inlined into its caller; the firs [context excerpt ends]

Recorded command/input/tool observations:

- `proto-entry-object-reference-20261011-07/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-entry-object-reference-20261011-07/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-entry-object-reference-20261011-07/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-entry-object-reference-20261011-07/native-disassembly.log.gz`: 972: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-entry-object-reference-20261011-07/native-disassembly.log.gz`: da7: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-entry-object-reference-20261011-07/compiled/a-0-1-4-verifier.log.gz`: processed 14 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `proto-entry-object-reference-20261011-07/native/kernel.log.gz`: [    0.482933] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-entry-object-reference-20261011-07/native/kernel.log.gz`: [    0.485662] busybox (71) used greatest stack depth: 13848 bytes left
- `proto-entry-object-reference-20261011-07/native/kernel.log.gz`: [    0.489202] busybox (73) used greatest stack depth: 13064 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 878 regular files and read 575 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-entry-object-reference-20261011-07/compiled/b-0-0-4-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/b-1-0-14-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/a-0-0-6-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/b-0-1-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/b-0-1-6-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/b-0-0-13-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/b-1-0-5-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-entry-object-reference-20261011-07/compiled/a-0-1-10-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

263 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-entry-object-reference-20261011-07.tar.gz.001.csv](proto-entry-object-reference-20261011-07.tar.gz.001.csv), [proto-entry-object-reference-20261011-07.tar.gz.002.csv](proto-entry-object-reference-20261011-07.tar.gz.002.csv).
