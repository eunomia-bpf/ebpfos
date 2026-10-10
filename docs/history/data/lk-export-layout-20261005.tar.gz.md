# lk-export-layout-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-export-layout-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 192,512 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3/I/V/S actual-record handoff (2026-10-05):** C++ object checks now
> follow each export/import signature's actual BTF IDs. An unrelated same-tag
> record in another C unit no longer makes the interface unknown. Published M3
> hashes, manifest/image and shared-type checks remain; no BTF/ELF records or
> code bodies change and no record is chosen by matching the expected hash.
> Real separate-unit export/import controls reproduce the old refusals and now
> pass; a changed referenced layout still refuses with the matching record
> retained elsewhere. Existing export/collection checks pass. Complete 6dff
> `cut:_raw_read_lock` still refuses **`get_fs_type: changed or missing layout:
> file_system_type`**; its object has duplicate layouts and FWD-versus-STRUCT
> pointer differences. Planned global/static 2/1, copies 5, duplication 1.67,
> scope joins 0; no kernel-group load. Four-vCPU #108 stock KVM rejects the
> positive-contract fixture's unguarded global pointer dereference with
> **`R1 invalid mem access 'mem_or_null'`**, verification **197 us**.
> **Programs loaded 0 / admitted 0 / costs unmeasured / linked composed 0 /
> BusyBox gain 0**. R's independent original 6dff count stays 16 clean running
> of 994. General L1 import emission/full linked publication remain open.
> Raw `results/lk-export-layout-20261005.tar.gz`; temporary own outputs removed
> and results archived. Deleted producers absent and unused.

Recorded command/input/tool observations:

- `lk-export-layout-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-jdcgotfo/image.c -o /tmp/lk-collection-jdcgotfo/image.o
- `lk-export-layout-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-jdcgotfo/image.o
- `lk-export-layout-20261005/collection-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-jdcgotfo/image.o --out /tmp/lk-collection-jdcgotfo/types.json

Observed results (source statements, including failed attempts):

- `lk-export-layout-20261005/after-contract.log`: actual linked export interface type version mismatch: get_fs_type: changed or missing layout: file_system_type
- `lk-export-layout-20261005/after-same-object.log`: actual linked export interface type version mismatch: get_fs_type: changed or missing layout: file_system_type
- `lk-export-layout-20261005/before/calls.tsv`: rows=22
- `lk-export-layout-20261005.tar.gz:artifact-counts`: member_bytes=613122
- `lk-export-layout-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=11
- `lk-export-layout-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 145 regular files and read 86 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-export-layout-20261005/control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-export-layout-20261005/kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-export-layout-20261005.tar.gz.001.csv](lk-export-layout-20261005.tar.gz.001.csv).
