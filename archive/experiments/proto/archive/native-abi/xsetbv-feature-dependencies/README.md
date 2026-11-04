# XSETBV feature dependencies and read/write index asymmetry

Question: what constraints does XSETBV impose beyond the supported-feature
mask when initializing extended processor state?

Setup: one native module in a four-vCPU KVM guest, worker bound to CPU 1.
Seven index/value pairs × two parent-register patterns × eight trials ×
task/hard-timer context give 224 calls and 112 pinned hard timers. CPUID's
supported XCR0 mask and the original XCR0 are both 7 (x87, SSE, AVX).
The optional XGETBV index-1 read is supported and returns 2 at setup.

Each closed IRQ-disabled assembly window attempts one XSETBV, captures full
RAX/RDX/RCX and flags, reads the resulting XCR0, restores its complete original
value, and reads it again before C resumes. A further XGETBV(0) checks
restoration outside the window. Linux's existing `EX_TYPE_FAULT=2` recovery
returns the actual exception vector in RAX and reaches a local fault marker.
Mode 0 zeros the upper parent-register halves; mode 1 fills them with
`0xdecafbad`, `0x87654321` and `0xdeadbeef` respectively, preserving the
low EDX:EAX value and ECX index. Emitted assembly confirms full input moves,
result captures before the observer reads, and restoration before any ordinary
C call. CR4 and GS stay unchanged; timers and worker are joined before removal.
The probe uses no SIMD instruction or FPU ownership change.

Result, one real KVM initialization, guest exit 0:

| Index | Attempted mask | Calls | Result / XCR0 after attempt |
|---|---|---:|---|
| 0 | 7 | 32 | Success / 7 |
| 0 | 1 or 3 | 64 | Success / attempted mask |
| 0 | 0 | 32 | Vector 13 / original 7 retained |
| 0 | 5 (AVX enabled, SSE disabled) | 32 | Vector 13 / original 7 retained |
| 0 | `0x8000000000000007` | 32 | Vector 13 / original 7 retained |
| 1 | 7 | 32 | Vector 13 / original 7 retained |

All 112 clean/dirty input pairs have identical success/fault and XCR0 results.
In all 96 successes, complete RAX/RDX/RCX inputs survive unchanged. In all
128 recoveries, Linux replaces RAX with 13 (general protection), while full
RDX/RCX remain unchanged. Every original/restored XCR0 is 7; full CR4 stays
`0x350ef0`. Flags and CPU/context checks pass, with zero semantic failures or
timeouts. Task preemption count is 1; hard counts are 65,537 (60 calls),
65,538 (51), or 65,793 (one, also including a soft-IRQ bit). Entry/return
counts agree; the overlapping work was not traced. Hard-IRQ mask is 65,536,
IRQs are disabled in the window and page-fault-disable counts stay zero.
No build warning, guest WARNING/BUG, watchdog notice or assertion failure
occurred. The independent audit matches every exported field against all
674 raw semantic records; maximum message is 251 characters. Exception error
codes and FPU register contents were not measured.

What it teaches: masks 0 and 5 are subsets of the supported mask but still
invalid. Mandatory x87 state and AVX's dependence on SSE constrain valid
combinations. A readable index 1 is not writable through XSETBV. The
[Intel XSETBV reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=624)
describes these constraints, ECX selection and low EDX:EAX operands.
Frozen Linux `b809cfaaf37b:arch/x86/include/asm/fpu/xcr.h` constructs the
64-bit write from those halves; `arch/x86/mm/extable.c:ex_handler_fault()`
explains RAX's recovery vector. Both are retained in raw source. Preserve
source initialization, full mask dependencies and exception effects rather
than treating supported bits as independently selectable. This is native
AMD/KVM evidence; no BPF program, verifier admission, JIT, boot handoff,
FPU-data restoration, ownership transfer or NMI protocol ran.

Task/hard median successful windows are 19,765/19,925 ns; fault windows
18,560/18,750 ns. Maximum operation is 42,060 ns; largest timer wait is
622,640 ns including the requested 500,000 ns delay. Windows include the
attempted/restoring writes, observer reads, snapshots and clocks. They do
not isolate instruction cycles or support a compiled/native comparison;
virtualization and outlier causes were not traced.

Raw: `results/px3-xsetbv-feature-dependencies-20261010-01/`, 13 compressed
files retained. This README is its analysis; [measurements.csv](measurements.csv)
contains all 228 key rows, 54,043 bytes. Existing guest image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. No canonical IR, BTF or image copied;
no whole-image batch ran.

Reproduce from the repository root with a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/xsetbv-feature-dependencies/run.py --out results/px3-xsetbv-feature-dependencies-<new-run>
python3 archive/experiments/proto/archive/native-abi/xsetbv-feature-dependencies/analyze.py --out results/px3-xsetbv-feature-dependencies-<new-run>
```
