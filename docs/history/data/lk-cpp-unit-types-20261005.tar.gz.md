# lk-cpp-unit-types-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-unit-types-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Twenty native host result cases pass, including actual C++ U cuts; changed field,
> packing and size controls refuse. Existing import ABI and compiled-entry unit
> tests pass. Raw `results/lk-cpp-unit-types-20261005/`. One initial negative-test
> packing change had no IR layout difference and was corrected to a padded shape;
> it is a harness correction, not an additional compiler defect. No removed
> generator restored/called. No fresh KVM programs, admissions or costs measured;
> full canonical composed count remains unmeasured. Latest retained scalar fixture:
> 2 active/6 cumulative programs, 3 global/0 static admitted members, duplication
> 4/3; body-inclusive native/owned/borrowed 2.77/18.75/18.48 ns, BusyBox composed 0.

Recorded command/input/tool observations:

- `lk-cpp-unit-types-20261005/before/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /tmp/lk-unit-types-l18eanid/source.c -o /tmp/lk-unit-types-l18eanid/source.bc
- `lk-cpp-unit-types-20261005/before/commands.log`: COMMAND /workspaces/repository/.build/lk-component-linker/link --members /tmp/lk-unit-types-l18eanid/members.txt --units /tmp/lk-unit-types-l18eanid/units.tsv --out /tmp/lk-unit-types-l18eanid/linked.bc --graph /tmp/lk-unit-types-l18eanid/calls.tsv
- `lk-cpp-unit-types-20261005/before/commands.log`: component unit ABI mismatch: shared

Observed results (source statements, including failed attempts):

- `lk-cpp-unit-types-20261005/before/commands.log`: component unit ABI mismatch: shared
- `lk-cpp-unit-types-20261005/actual-final/fields-refusal.log`: component unit ABI mismatch: shared
- `lk-cpp-unit-types-20261005/actual-final/packed-refusal.log`: component unit ABI mismatch: shared
- `lk-cpp-unit-types-20261005.tar.gz:artifact-counts`: member_bytes=220292
- `lk-cpp-unit-types-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `lk-cpp-unit-types-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 56 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-unit-types-20261005/units/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-unit-types-20261005.tar.gz.001.csv](lk-cpp-unit-types-20261005.tar.gz.001.csv).
