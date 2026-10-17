# Interrupt flags, MSR reads and this-CPU addressing

Question: what do three machine operations cost, and what types can the
existing verifier give their results?

Setup: a 2 MiB, one-vCPU ring-0 KVM guest executes fixed instruction sequences
emitted by the small C++ test emitter and native Clang 18 functions. It has
identity page tables and a GS base containing a self pointer. Nine batches of
20,000 calls compare inline native code, native function calls and emitted
function calls. Save/restore are separate stubs; their pair is timed together.
This emitter is only a byte-level prototype, not a BPF JIT or product code.
A separate four-vCPU Linux KVM guest uses the unchanged stock verifier with the
existing L1 test-image registrations. It loads seven small programs; those
programs are not executed. No whole-image batch runs.

Result (`20261010-01`): IF was 1 before save, 0 inside, and 1 after restore.
Native and emitted MSR/GS reads both returned 196608, the configured guest
base. Median **virtual TSC ticks per operation**:

| Operation | Inline native | Native call | Emitted call |
|---|---:|---:|---:|
| IRQ save+restore | 17.90 | 18.14 | 18.72 |
| RDMSR of GS_BASE | 124.74 | 129.21 | 127.63 |
| GS self-pointer load | 3.34 | 3.34 | 5.38 |

These are not hardware core-cycle counts. Scheduling outliers reach 505 ticks
for a native MSR call; all samples are retained. The separate callable stubs
include ABI glue and RET, so this is not an in-place BPF JIT cost measurement.
A real Linux per-CPU base is not this guest's convenient self-pointer slot.

Stock admission: matched IRQ save/restore accepted; unmatched save and forged
restore rejected (`EINVAL`). The MSR scalar and the original Linux
`this_cpu_off` scalar read accepted; dereferencing either scalar rejected
(`EACCES`). The MSR control uses the existing safe-read proof service, rather
than the emitted KOperation opcode, so no new KOperation admission is claimed.

What it teaches: IRQ flags need the verifier's matched stack token, not an
ordinary arbitrary integer. An MSR value can be a scalar; a value numerically
equal to a memory address still needs a valid pointer-producing contract.
Linux `this_cpu_off` is a relocation delta, not a typed section pointer. Cheap
instruction emission does not solve that type problem. Save+disable and
restore each require instruction and ABI sequences; they must not be described
as a single x86 instruction merely because they are one source macro.

Raw: `results/px3-koperations-20261010-01/` (`instruction.log.gz`,
`linux-console.log.gz`, `build.log.gz`, `cycles.json`, `linux-summary.txt`).
The Linux image is read directly from
`.build/p-rdmsr-admission-20261009/arch/x86/boot/bzImage`; it is the existing
Linux 7.1.8 test image with L1 descriptors, not the canonical image.

Reproduce: `python3 experiments/proto/archive/native-abi/koperation-instructions/run.py --out
results/px3-koperations-<unique-run>` (optional `--image` must contain the
existing RDMSR proof-service BTF). No inputs or images are copied.
