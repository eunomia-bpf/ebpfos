# p-native-stack-facts-20261013

Recorded 2026-10-10 from `results/p-native-stack-facts-20261013`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/native-stack-facts-20261013.md](../../../experiments/p-asm-files/native-stack-facts-20261013.md):

> WK `140427Z` ranks this caller at **841 overlapping BusyBox closures**; P-owned admission losses **0** before selection. Matching compiler arms preserve 20 effect calls and four stores; only four redundant RSP reads and one merged restore disappear. Stack observations, unknown calls and nonordinary ABI sites stay excluded. No new native entry, hardware lifting, KOperation or verifier rule; the same **210 / 153 / 57** image is used.
> The actual caller and its original FS/GS-reader bodies emit together; its KVM load reaches the source global, then rejects at 29 processed instructions: **“R7 invalid mem access 'mem_or_null'”** at the original task-field store. V/U: incoming task nullability remains; no source NULL assumption is inserted and no Linux entry executes. The bounded family differential compares exact return values, call count/trace and untouched escape storage; it is not a Linux-entry execution proof.
> Compressed raw `results/p-native-stack-facts-20261013/` retains both compiler arms, scoped original bodies, failed setup, controls and one owned 240-second KVM guest (power-off/reclaimed); key CSV. WK handoff: same image `.build/p-native-cpu-getters-20261013/image`, source unit `.build/p-native-stack-facts-20261013/source-unit/native.bc` before source linking, and the committed compiler rule. Full-run effect remains WK work.

Recorded command/input/tool observations:

- `p-native-stack-facts-20261013/before-root-codegen.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/p-native-stack-facts-20261013/before-root/assembly-requirements.bc -o /tmp/p-native-stack-facts-20261013/before-root/program.o
- `p-native-stack-facts-20261013/before-called-codegen.log.gz`: 0.	Program arguments: llc-18 -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/p-native-stack-facts-20261013/before-called/assembly-requirements.bc -o /tmp/p-native-stack-facts-20261013/before-called/program.o
- `p-native-stack-facts-20261013/family-callers/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-native-stack-facts-20261013/assembly-build.log.gz`: /tmp/p-native-stack-facts-20261013/source/tools/componentizer/plan/asm_stack_call.h:92:16: error: no matching member function for call to 'addFnAttr'
- `p-native-stack-facts-20261013/before-root-codegen.log.gz`: LLVM ERROR: Named registers not implemented for this target
- `p-native-stack-facts-20261013/assembly-build.log.gz`: In file included from /tmp/p-native-stack-facts-20261013/source/tools/componentizer/plan/x86_ir_pass.cpp:40:
- `p-native-stack-facts-20261013/assembly-build.log.gz`: 1 error generated.
- `p-native-stack-facts-20261013/family-callers/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-native-stack-facts-20261013/family-callers/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-native-stack-facts-20261013/family-callers/family.csv.gz`: numeric.calls.count=8192

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 114 regular files and read 76 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-native-stack-facts-20261013.001.csv](p-native-stack-facts-20261013.001.csv).
