# q-kop-driver-data-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-driver-data-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 2,936,832 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The data emitted by the driver passed a separate four-vCPU KVM regression
> on the unchanged pointer/tag image (SHA-256
> `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`):
> six stock-verifier admissions, 384 executions with JIT/native byte agreement,
> and four rejected negative cases. This is descriptor execution, not execution
> of the rejected root. Raw builds, data, source failures, tests and guest output
> are in `results/q-kop-driver-data-20261005/`.

Recorded command/input/tool observations:

- `q-kop-driver-data-20261005/canonical-one/work/5043/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-driver-data-20261005/canonical-one/work/5043/abi.bc -o /workspaces/repository/results/q-kop-driver-data-20261005/canonical-one/objects/5043.o
- `q-kop-driver-data-20261005/final-compile/work/5043/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/q-kop-driver-data-20261005/final-compile/work/5043/abi.bc -o /workspaces/repository/results/q-kop-driver-data-20261005/final-compile/objects/5043.o
- `q-kop-driver-data-20261005/pointer-kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Mon Oct  5 01:16:38 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-driver-data-20261005/canonical-one/work/5043/codegen.log`: error: couldn't allocate output register for constraint '{rsp}' at line 2149886833
- `q-kop-driver-data-20261005/canonical-one/work/5043/codegen.log`: LLVM ERROR: Named registers not implemented for this target
- `q-kop-driver-data-20261005/guest-results-test-final.log`: PASS: printk-split boundaries retain case attribution; split PROGRAM status retains FD and load checks
- `q-kop-driver-data-20261005/canonical-one/inventory/functions.tsv`: rows=20895
- `q-kop-driver-data-20261005/canonical-one/inventory/functions.tsv`: numeric.internal_calls.count=20895
- `q-kop-driver-data-20261005.tar.gz:artifact-counts`: regular_files=104
- `q-kop-driver-data-20261005.tar.gz:artifact-counts`: member_bytes=13994078
- `q-kop-driver-data-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10

The extract contains 10,059 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 104 regular files and read 64 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-driver-data-20261005.tar.gz.001.csv](q-kop-driver-data-20261005.tar.gz.001.csv), [q-kop-driver-data-20261005.tar.gz.002.csv](q-kop-driver-data-20261005.tar.gz.002.csv).
