# lk-retained-members-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-retained-members-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **U/I/R/M3 retained-member and entry handoff (2026-10-05):** `link.cpp` now
> retains U's `ebpfos.cut.retain` bodies as local subprograms; the previous cached
> assembly dropped one into an unresolved import and libbpf refused it. Explicit
> members retain authoritative-unit precedence; competing retained copies refuse
> until a helper unit is supplied. Unmarked bodies and genuine indirect-member
> inventories keep their current boundary/typed-lowering requirements.
> Inventory columns `unit_root` and `component_entry` come from C++. The build
> orchestrator prepares unit roots and emits entries only for manifest exports.
> Thus a private helper lacking native FUNC BTF builds inside the exporter rather
> than requiring a nonexistent independent native entry. Both implicit and
> explicit helper forms open in the real C++ entry/publication/link host pipeline:
> 2 source members, 1 export/program, unchanged cached inputs.
> Four-vCPU #17 KVM admits the linked object plus an explicit-member control:
> **2 loads / 2 unique fixture members / global 2, static 0 / duplication 1.0 /
> scope joins 0 / verification 112 us**. Execution/publication and costs remain
> unmeasured; **linked BusyBox composed 0 / BusyBox admission gain 0**. Raw,
> including the initial no-entry-section harness failure, is archived at
> `results/lk-retained-members-20261005.tar.gz`; completed own builds removed.
> No deleted producer restored/called. General L1 imports/full linked publication
> remain open; R's separate a306 clean running count remains 14/1,020.

Recorded command/input/tool observations:

- `lk-retained-members-20261005/final-host/commands.log`: COMMAND clang -O1 -g -fPIC -emit-llvm -c /workspaces/repository/.build/lk-component-linker/host-test/retained/source.c -o /workspaces/repository/.build/lk-component-linker/host-test/retained/source.bc
- `lk-retained-members-20261005/final-host/commands.log`: COMMAND /workspaces/repository/.build/lk-component-linker/host-test/split --input /workspaces/repository/.build/lk-component-linker/host-test/retained/source.bc --out /workspaces/repository/.build/lk-component-linker/host-test/retained/cut --count 3 --cut-native-callees --native-addresses /workspaces/repository/.build/lk-component-linker/host-test/retained/addresses.tsv --native-btf-functions /workspaces/repository/.build/lk-component-linker/host-test/retained/native.txt
- `lk-retained-members-20261005/final-host/commands.log`: READY	0	/workspaces/repository/.build/lk-component-linker/host-test/retained/cut/units/0.bc

Observed results (source statements, including failed attempts):

- `lk-retained-members-20261005/final-host/commands.log`: error: Linking globals named 'helper': symbol multiply defined!
- `lk-retained-members-20261005/final-host/duplicate-refusal.log`: error: Linking globals named 'helper': symbol multiply defined!
- `lk-retained-members-20261005/before-calls.tsv`: rows=1
- `lk-retained-members-20261005/before-calls.tsv`: counts.kind.import_boundary=1
- `lk-retained-members-20261005/before-layout.tsv`: rows=1
- `lk-retained-members-20261005.tar.gz:artifact-counts`: member_bytes=323775
- `lk-retained-members-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=17
- `lk-retained-members-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 256 regular files and read 180 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-retained-members-20261005/units/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-retained-members-20261005/units-final/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-retained-members-20261005.tar.gz.001.csv](lk-retained-members-20261005.tar.gz.001.csv).
