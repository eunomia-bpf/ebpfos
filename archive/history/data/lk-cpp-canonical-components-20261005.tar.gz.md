# lk-cpp-canonical-components-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-canonical-components-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 24,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> R can schedule `ebpfos-native-globals,verify` through that option when retaining
> units before dispatch/private ABI packing. No Python member/import/schedule
> generation, cached unit mutation or ELF post-processing. Host controls verify
> one typed extern state symbol, 18 live native results and unbound-state refusal;
> constant, admission-root and contract/SCC controls pass. Raw
> `results/lk-cpp-canonical-components-20261005/`. No fresh KVM programs/admissions/
> costs or composed measurement. Latest retained fixture: 2 active/6 cumulative
> programs, 3 global/0 static admitted members, duplication 4/3; body-inclusive
> native/owned/borrowed costs 2.77/18.75/18.48 ns, BusyBox composed 0. General L1
> import lowering and full linked canonical execution remain open.

Recorded command/input/tool observations:

- `lk-cpp-canonical-components-20261005/host-final/commands.log`: COMMAND clang -O1 -g -fPIC -emit-llvm -c /tmp/lk-unit-passes-u0_ctdxh/source.c -o /tmp/lk-unit-passes-u0_ctdxh/source.bc
- `lk-cpp-canonical-components-20261005/host-final/commands.log`: COMMAND clang -O1 -g -c /tmp/lk-unit-passes-u0_ctdxh/source.c -o /tmp/lk-unit-passes-u0_ctdxh/image.o
- `lk-cpp-canonical-components-20261005/host-final/commands.log`: COMMAND pahole -J /tmp/lk-unit-passes-u0_ctdxh/image.o

Observed results (source statements, including failed attempts):

- `lk-cpp-canonical-components-20261005/struct_unmap_desc-bound.log`: component import refused: __mt_dup: shared type version mismatch or unknown: anon.9
- `lk-cpp-canonical-components-20261005/struct_sigqueue-bound.log`: component import refused: task_clear_jobctl_pending: shared type version mismatch or unknown: anon.1780
- `lk-cpp-canonical-components-20261005/struct_unmap_desc-bound.log`: COMMAND .build/lk-component-linker/link --manifest .build/m3-cpp-port/manifest.json --component struct:unmap_desc --units .build/r-f696-route/unified/units/functions.tsv --unit-pass-plugin .build/lk-component-linker/plugins/route_globals.so --unit-passes ebpfos-native-globals,verify --out .build/lk-component-linker/cohort/component.bc --graph results/lk-cpp-canonical-components-20261005/struct_unmap_desc-bound-calls.tsv --layout results/lk-cpp-canonical-components-20261005/struct_unmap_desc-bound-layout.tsv --native-addresses /workspaces/canonical/20261004-f696333e3/native-addresses.tsv --native-btf-functions .build/r-f696-route/uni
- `lk-cpp-canonical-components-20261005/host-final/commands.log`: COMMAND /workspaces/repository/.build/lk-component-linker/link --members /tmp/lk-unit-passes-u0_ctdxh/members.txt --units /tmp/lk-unit-passes-u0_ctdxh/units.tsv --out /tmp/lk-unit-passes-u0_ctdxh/linked.bc --graph results/lk-cpp-canonical-components-20261005/host-final/calls.tsv --unit-pass-plugin /workspaces/repository/.build/lk-component-linker/plugins/route_globals.so --unit-passes ebpfos-native-globals,verify
- `lk-cpp-canonical-components-20261005/struct_cpu_vfs_cap_data-calls.tsv`: rows=8
- `lk-cpp-canonical-components-20261005/struct_cpu_vfs_cap_data-calls.tsv`: counts.kind.indirect_or_machine=7
- `lk-cpp-canonical-components-20261005/struct_cpu_vfs_cap_data-calls.tsv`: counts.kind.compiled_direct=1

The extract contains 1,537 observation/field/table rows from 31 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 77 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-canonical-components-20261005.tar.gz.001.csv](lk-cpp-canonical-components-20261005.tar.gz.001.csv).
