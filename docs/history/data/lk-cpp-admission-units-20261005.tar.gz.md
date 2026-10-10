# lk-cpp-admission-units-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-admission-units-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Actual C++ U/entry/publication controls: one ELF, two fentry roots, two distinct
> native-signature BTF exports, one shared source ELF body; ten host result cases
> pass, source-static/export-global policy preserved, whole-module re-extraction
> agrees. Existing context/resumable/import-effects controls pass. Raw
> `results/lk-cpp-admission-units-20261005/`; initial BTF-name lookup failure is
> retained in paired/, final ELF controls in artifact-final/. No deleted generator
> restored/called. No new KVM loads, admissions or costs; full canonical composed
> count unmeasured. Latest retained fixture: 2 active/6 cumulative programs,
> 3 admitted global members (0 static), duplication 4/3; body-inclusive costs
> 2.77/18.75/18.48 ns native/owned/borrowed, BusyBox composed 0.

Recorded command/input/tool observations:

- `lk-cpp-admission-units-20261005/paired/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /tmp/lk-admission-units-2da70cgt/source.c -o /tmp/lk-admission-units-2da70cgt/source.bc
- `lk-cpp-admission-units-20261005/paired/commands.log`: COMMAND clang -O1 -g -c /tmp/lk-admission-units-2da70cgt/source.c -o /tmp/lk-admission-units-2da70cgt/image.o
- `lk-cpp-admission-units-20261005/paired/commands.log`: COMMAND pahole -J /tmp/lk-admission-units-2da70cgt/image.o

Observed results (source statements, including failed attempts):

- `lk-cpp-admission-units-20261005/artifact-final/commands.log`: compiled admission/export mismatch: ebpfos_program_a7937b64b8ca
- `lk-cpp-admission-units-20261005/artifact-final/stale-refusal.log`: compiled admission/export mismatch: ebpfos_program_a7937b64b8ca
- `lk-cpp-admission-units-20261005/paired/layout.tsv`: rows=7
- `lk-cpp-admission-units-20261005/paired/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/i-indirect/route_entry.so -passes=ebpfos-route-entry,verify /tmp/lk-admission-units-2da70cgt/cut/units/0.bc -o /tmp/lk-admission-units-2da70cgt/first.bc
- `lk-cpp-admission-units-20261005/paired/commands.log`: {"first":{"arguments":["i64"],"btf_func":3,"btf_proto":2,"entry":"ebpfos_function_entry","entry_calling_convention":0,"result":"i64","source_calling_convention":0}}
- `lk-cpp-admission-units-20261005.tar.gz:artifact-counts`: member_bytes=359831
- `lk-cpp-admission-units-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10
- `lk-cpp-admission-units-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 145 regular files and read 107 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-admission-units-20261005/legacy-final/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-cpp-admission-units-20261005/legacy-units/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-admission-units-20261005.tar.gz.001.csv](lk-cpp-admission-units-20261005.tar.gz.001.csv).
