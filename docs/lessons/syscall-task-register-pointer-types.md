# A typed syscall register frame differs from its raw address

The runtime address of a saved register frame and the verifier's pointer type
are distinct facts. A raw syscall tracepoint argument can contain the correct
address while remaining a scalar; a C cast does not grant memory access.

On 2026-10-10 the [PX3 task-register prototype](../../experiments/proto/syscall-task-registers/README.md)
executed 192 real `gettid` syscall entries in separate native/BPF KVM guests:
64 native, 64 raw entries using the typed current-task/register helpers and
64 typed BTF entries. All thirteen sampled fields matched the controlled
six arguments and expected return state; the helper reader matched the independently supplied
entry pointer. The BTF reader used the typed entry pointer directly; its
self-comparison is not an independent task-frame identity measurement. Original AX named syscall 186, but saved AX was -ENOSYS at
entry. The completed syscall returned the thread ID. Entry AX is not the
completed result.

Stock verification gave `bpf_get_current_task_btf` a trusted task pointer,
but `bpf_task_pt_regs` returned an ordinary `ptr_pt_regs`. BTF syscall entry
supplied `trusted_ptr_pt_regs` directly. Both admitted readable fields, whose
values remained scalars, at 55 instructions / 799 JIT bytes versus 51 / 260.
Raw-address field reads, scalar-task helper arguments and register writes all
rejected with EACCES. No rejected program was executed or stock check changed.

A second load-only KVM run saved exact JIT text: the helper-based reader has
thirteen address-range checks preceding its field loads; the trusted entry
has none. Public bytecode reports nineteen normal loads and zero probe loads
in both, because unsigned modes are normalized on export. Trust affects actual
code even when that dump conceals the difference. The 539-byte total gap also
includes helper acquisition and other instructions; it is not a measured
latency or isolated check cost.

Evidence: `results/px3-syscall-task-registers-20261010-01/` contains the executed
frames and stock verdicts; `results/px3-syscall-task-registers-20261010-02/`
contains the repeated load verdicts and bytecode/JIT inspection, with zero
entry cases. Their combined [CSV](../../experiments/proto/syscall-task-registers/measurements.csv)
keeps every frame, expected values, errors, sizes and code-inspection counts.

Using an actual typed entry avoids these observed protected-load sequences;
using existing typed helpers is another readable route. Inventing trust from
raw address equality would bypass the required verifier contract. Neither
route grants register-write authority, makes register values into kernel
pointers, or proves hardware entry before the native kernel built the frame.
Compiling the real entry closure remains open. [Design P3/P4/P7/P8](../design.md)
owns faithful typed entry and machine handoff; this prototype adds no product
policy or lowering. Related: [context ABI](syscall-prototype-context.md),
[exported load normalization](translated-bytecode-load-modes.md), and
[syscall user stores](syscall-user-store-failure-effects.md).
