# A typed syscall register frame differs from its raw address

The runtime address of a saved register frame and the verifier's pointer type
are distinct facts. A raw syscall tracepoint argument can contain the correct
address while remaining a scalar; a C cast does not grant memory access.

## What happened

On 2026-10-10 [1da808fc](https://github.com/eunomia-bpf/ebpfos/commit/1da808fc)'s [PX3 task-register prototype](../../experiments/proto/archive/native-abi/syscall-task-registers/analysis.md)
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
entry cases. Their combined [CSV](../../experiments/proto/archive/native-abi/syscall-task-registers/measurements.csv)
keeps every frame, expected values, errors, sizes and code-inspection counts.

The four-vCPU guest is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/GNU ld 2.42, with Clang 18.1.3 O2/BPF v3 and QEMU 8.2.2 KVM.
The controller pins itself to CPU 0. Both typed paths read resident frames;
the load-only inspection supplies no further entry samples.
[Complete identities and two-run scope](../../experiments/proto/archive/native-abi/syscall-task-registers/analysis.md).

## Root cause

Inference: equating the correct frame address with a trusted pointer type
would discard the entry/helper contract the stock verifier actually checks.
Source casts preserve bits but do not supply authority or trust. Independent
native/helper frame comparisons and the BTF reader's self-comparison are
different observations; the latter cannot independently establish current-task
frame identity. [Actual verifier types and observation paths](../../experiments/proto/archive/native-abi/syscall-task-registers/analysis.md).

## Options and trade-offs

Using an actual typed entry avoids these observed protected-load sequences;
using existing typed helpers is another readable route. Inventing trust from
raw address equality would bypass the required verifier contract. Neither
route grants register-write authority, makes register values into kernel
pointers, or proves hardware entry before the native kernel built the frame.
Both readable paths preserve the measured Linux fields and entry result,
with different emitted text/helper work and no isolated latency comparison.
Carrying the actual typed entry costs context/compiler integration; acquiring
it through existing helpers adds calls and the observed range checks.
Checking address equality at runtime cannot establish missing static authority.
Compiling the real entry and caller closure takes more work and remains open.
[Design P3/P4/P7/P8](../../docs/design.md) requires faithful typed context and hardware
handoff; stock field-read admission supplies no permission to mutate registers.

## Decision and rule location

Keep pointer bits, readable type, trust and field-write authority separate
under [design Verification and execution contexts](../../docs/design.md). The two
prototype interfaces are observations of the stock contract, not a chosen
product entry policy or new native bridge. [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps
stock checks unchanged and requires actual execution for execution claims.

## Notice it early

Inspect the actual entry/helper return types and negative loads before
attaching a reader. Compare saved original syscall number, entry AX and final
result separately; do not label a self-comparison independent identity
evidence. Preserve raw load failures, public bytecode and actual JIT text,
and keep a load-only inspection separate from executed samples.
[192 executed frame samples and separate inspection rows](../../experiments/proto/archive/native-abi/syscall-task-registers/measurements.csv).

## Related lessons

[Context ABI](syscall-prototype-context.md),
[exported load normalization](translated-bytecode-load-modes.md), and
[syscall user stores](syscall-user-store-failure-effects.md).
