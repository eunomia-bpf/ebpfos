# lk-unit-pointees-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-unit-pointees-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3/V cached member-type handoff (2026-10-05):** C++ unit assembly now
> compares retained source pointee layouts before ordinary LLVM type remapping.
> Opaque pointer ABIs alone accepted a stale callee's same-size field reorder:
> the linked host returned 100 instead of the source result 7. Recursive records
> and array dimensions reproduce the defect and now refuse. Matching types and
> typedef aliases pass 24 linked host comparisons; actual U/R, pointer-storage
> and wide/byval entry controls pass. Keep source debug contracts on cut units;
> missing/forward records are incomplete evidence, not proof of a layout match.
> No bodies, global/static policy, BTF contracts or verifier rules changed.
> Raw `results/lk-unit-pointees-20261005.tar.gz`. **New loads/admissions 0/0 /
> costs unmeasured / linked BusyBox composed 0**. R's newest a306 observation is
> 758/17/14 clean running of 1,020; current 991-root / 260 matching-source running
> is still unmeasured. General L1 import emission remains open. Completed own
> host outputs are removed and archived; no deleted producer restored/called.

Recorded command/input/tool observations:

- `lk-unit-pointees-20261005/context/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/lk-component-linker/host-test/source.c -o /workspaces/repository/.build/lk-component-linker/host-test/source.bc
- `lk-unit-pointees-20261005/context/commands.log`: COMMAND clang -O1 -g -c /workspaces/repository/.build/lk-component-linker/host-test/source.c -o /workspaces/repository/.build/lk-component-linker/host-test/image.o
- `lk-unit-pointees-20261005/context/commands.log`: COMMAND pahole -J /workspaces/repository/.build/lk-component-linker/host-test/image.o

Observed results (source statements, including failed attempts):

- `lk-unit-pointees-20261005/context/commands.log`: linked native context root ABI or attach target mismatch: wide
- `lk-unit-pointees-20261005/context/commands.log`: linked export refused: wide: loading image BTF function type mismatch or unavailable
- `lk-unit-pointees-20261005/context/calls.tsv`: rows=5
- `lk-unit-pointees-20261005/context/calls.tsv`: counts.kind.import_boundary=2
- `lk-unit-pointees-20261005/context/calls.tsv`: counts.kind.compiled_direct=3
- `lk-unit-pointees-20261005.tar.gz:artifact-counts`: member_bytes=162870
- `lk-unit-pointees-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `lk-unit-pointees-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 69 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-unit-pointees-20261005/units/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-unit-pointees-20261005.tar.gz.001.csv](lk-unit-pointees-20261005.tar.gz.001.csv).
