# u-c775-retain-round-20261005.tar.gz

Recorded 2026-10-10 from `results/u-c775-retain-round-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 1,028,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The final image and the preceding filtered run completed four-vCPU KVM
> loading and composed BusyBox execution with identical native-control output
> and no first divergence. Raw output: `results/u-c775-final-round-20261005.tar.gz`,
> `results/u-c775-retain-round-20261005.tar.gz`,
> `results/u-provider-c775-20261005.tar.gz`, and
> `results/u-inline-trial-20261005.tar.gz`. R's broad reference is
> `results/r-unified-c775-20261005.tar.gz`. The final archive includes both
> the generated include and full binding manifest; images and IR remain out
> of `results/`.

Recorded command/input/tool observations:

- `u-c775-retain-round-20261005/12417-9.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-c775-native/compiler/machine.so -passes=function(instcombine,dce),u-prune-unused-externs,verify /workspaces/repository/.build/u-c775-native/unified/functions/12417/8.bc -o /workspaces/repository/.build/u-c775-native/unified/functions/12417/9.bc
- `u-c775-retain-round-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `u-c775-retain-round-20261005/6423-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/u-c775-native/unified/functions/6423/10.bc -o /workspaces/repository/.build/u-c775-native/unified/objects/6423.o

Observed results (source statements, including failed attempts):

- `u-c775-retain-round-20261005/12417-9.log`: LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations
- `u-c775-retain-round-20261005/round-driver.log`: {"cohort": 1009, "built": 145, "accepted": 22, "load_attempted": 22, "loaded": 22, "bound": 22, "running": 18, "exercised": 19, "compiled_calls": 2782, "fallbacks": 17, "typed_lease_present": true, "native_control_equal": true, "component": true, "note": "Exact admitted objects, native bindings emitted by LLVM.", "workload_ok": true, "clusters": [{"stage": "extract", "failure": "unavailable_native_import", "functions": 824}, {"stage": "load", "failure": "other_verifier_or_interleaved", "functions": 54}, {"stage": "load", "failure": "typed_container_offset", "functions": 22}, {"stage": "codegen", "failure": "<inline asm>:1:2: error:
- `u-c775-retain-round-20261005/12417-9.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-c775-native/compiler/machine.so -passes=function(instcombine,dce),u-prune-unused-externs,verify /workspaces/repository/.build/u-c775-native/unified/functions/12417/8.bc -o /workspaces/repository/.build/u-c775-native/unified/functions/12417/9.bc
- `u-c775-retain-round-20261005/12106-entry.json`: vm_stat_account.source_calling_convention=0
- `u-c775-retain-round-20261005.tar.gz:artifact-counts`: regular_files=5854
- `u-c775-retain-round-20261005.tar.gz:artifact-counts`: member_bytes=4453416

The extract contains 27,882 observation/field/table rows from 360 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,854 regular files and read 3,110 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-c775-retain-round-20261005.tar.gz.001.csv](u-c775-retain-round-20261005.tar.gz.001.csv), [u-c775-retain-round-20261005.tar.gz.002.csv](u-c775-retain-round-20261005.tar.gz.002.csv), [u-c775-retain-round-20261005.tar.gz.003.csv](u-c775-retain-round-20261005.tar.gz.003.csv), [u-c775-retain-round-20261005.tar.gz.004.csv](u-c775-retain-round-20261005.tar.gz.004.csv).
