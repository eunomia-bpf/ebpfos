# p-kop-opcodes.tar.gz

Recorded 2026-10-10 from `results/p-kop-opcodes.tar.gz`. Run date 2026-10-05T01:09:29.725090+00:00 (raw mtime (run date unknown)); workstream P; stored allocation 18,124,800 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The generated `PAUSE` bytes and digest match the pinned live descriptor in
> `kernel/kernel/ebpfos/koperation_compiler_barrier.generated.h`. The existing
> descriptor loaded and executed in a real four-vCPU KVM guest with one native
> emission and return value zero: `results/p-kop-opcodes/kvm/guest.log`. Image
> SHA256: `e31bb1fdc4fbbd761f17782f729066b65870c7e711b7fb6621259aa164dd96f3`.
> This is execution evidence for the existing PAUSE KOperation, not a new
> BusyBox admission or composed takeover.

Recorded command/input/tool observations:

- `p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`: [    0.000000] Linux version 7.1.8-00288-g33aa758df946-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #101 SMP PREEMPT_DYNAMIC Sun Oct  4 22:30:59 UTC 2026

Observed results (source statements, including failed attempts):

- `p-kop-opcodes/guarded-irq-kvm-20261004/qemu-exit-code.txt`: 0
- `p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`: [    1.206305] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`: [    1.596454] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`: PREFETCHW_CPU_PASS=2 rounds=16
- `p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`: PREFETCHW_CPU_PASS=3 rounds=16
- `p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`: [    5.751826] probe-rdtsc (85) used greatest stack depth: 13032 bytes left

The extract contains 278 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-kop-opcodes.tar.gz.001.csv](p-kop-opcodes.tar.gz.001.csv).
