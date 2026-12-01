# m3-bitfield-abi-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-bitfield-abi-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M3; stored allocation 49,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/m3-components/UNIFIED-BITFIELDS.md](../../../docs/history/retired-experiments/m3-components/UNIFIED-BITFIELDS.md):

> Raw: `results/m3-bitfield-abi-20261005/` (`before.json`, `after.json`,
> `prepared.json`, `codegen.json`, `inputs.json`, test/compiler logs and the
> automatic `rerun.py`). Temporary prepared IR was deleted; the object is under
> the reused `.build/m3-unified-btf/objects/`.
> Arena compatibility provides isolation, not verification.

Recorded command/input/tool observations:

- `m3-bitfield-abi-20261005/choose_new_asid-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/m3-unified-btf/functions/2507/final.bc -o /workspaces/repository/.build/m3-unified-btf/objects/choose_new_asid.o

Observed results (source statements, including failed attempts):

- `m3-bitfield-abi-20261005/choose_new_asid-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-bitfield-abi-20261005/unified-build-snapshot.tsv`: counts.reason.opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3')=1
- `m3-bitfield-abi-20261005/prepared.json`: [0].reason=
- `m3-bitfield-abi-20261005/choose_new_asid-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/.build/m3-unified-btf/functions/2507/final.bc'.
- `m3-bitfield-abi-20261005/before-bitfield-tests.log`: ValueError: BTF type 2 is a by-value STRUCT
- `m3-bitfield-abi-20261005/before-bitfield-tests.log`: FAILED (errors=2)
- `m3-bitfield-abi-20261005/codegen.json`: [0].reason=

The extract contains 139 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m3-bitfield-abi-20261005.tar.gz.001.csv](m3-bitfield-abi-20261005.tar.gz.001.csv).
