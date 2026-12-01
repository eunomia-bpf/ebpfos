# p-loop-direct-slot-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-direct-slot-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 1,044,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/DIRECT-SLOT.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/DIRECT-SLOT.md):

> Raw: `results/p-loop-direct-slot-20261005/{paired/,legacy-regression/}`,
> with build logs and retained initial failures in the parent directory.
> Linux **7.1.8**, Clang/LLVM **18.1.3**, stock verifier budget **1,000,000**.
> The reused image is `.build/p-loop-kernel/arch/x86/boot/bzImage`, SHA-256
> `20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
> It contains kernel `23612aaa5` plus this step's code; raw source diff and
> image/compiler identities accompany the run. No image or large IR copy is
> stored in `results/`.

Recorded command/input/tool observations:

- `p-loop-direct-slot-20261005/verbose-control-interrupted.log`: Booting from ROM...
Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026
- `p-loop-direct-slot-20261005/paired/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026
- `p-loop-direct-slot-20261005/paired/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `p-loop-direct-slot-20261005/kernel-btf.txt`: '___GFP_RETRY_MAYFAIL_BIT' val=14
- `p-loop-direct-slot-20261005/kernel-btf.txt`: '___GFP_NOFAIL_BIT' val=15
- `p-loop-direct-slot-20261005/kernel-btf.txt`: 'duration' type_id=25984 bits_offset=288
- `p-loop-direct-slot-20261005/initial-compile.log`: subprocess.CalledProcessError: Command '['clang', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c', '/workspaces/repository/archive/experiments/p-planner/loop-steps/direct-slot.bpf.c', '-o', '/workspaces/repository/.build/p-loop-direct-slot/parent.bc']' returned non-zero exit status 1.
- `p-loop-direct-slot-20261005/legacy-regression.log`: LOOP_STEPS_KVM_PASS /workspaces/repository/results/p-loop-direct-slot-20261005/legacy-regression
- `p-loop-direct-slot-20261005/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#9)

The extract contains 790 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 42 regular files and read 25 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-direct-slot-20261005.tar.gz.001.csv](p-loop-direct-slot-20261005.tar.gz.001.csv).
