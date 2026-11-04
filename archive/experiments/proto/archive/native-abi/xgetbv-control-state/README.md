# XGETBV control-state prerequisites and index semantics

Question: does CPUID support alone make XGETBV usable, and do its indices
return the same mask or fail in the same way before OS initialization?

Setup: one native module in a four-vCPU KVM guest, worker bound to CPU 1.
Two CR4 states × two RCX parent-register patterns × four indices × eight
trials × task/hard-timer context give 256 calls and 128 pinned hard timers.
Indices are 0, 1, 2 and `0xffffffff`. RCX's upper half is zero or `0xdecafbad`;
RAX/RDX start at `0xdecafbad12345678` / `0x8765432189abcdef`.

Each IRQ-disabled assembly window writes either the original CR4 or the
same value with OSXSAVE (bit 18) cleared, reads back that installed value,
and executes XGETBV. Linux's existing `EX_TYPE_FAULT=2` recovery puts the
exception vector in RAX and reaches a separate local fault marker. Full
results and flags are captured; the exact original CR4 is restored inside
the assembly before C resumes. A separate CR4 read and successful XGETBV(0)
check restoration. GS stays untouched; timers and worker are joined before
module removal. Emitted assembly confirms full input registers, the single
studied opcode, flag captures and restoration preceding any ordinary C call.
No XSETBV or SIMD instruction is used.

Result, one real KVM initialization, guest exit 0. XSAVE is supported,
CPUID.(D,1).EAX bit 2 is 1, and the original XCR0 is 7.

| CR4.OSXSAVE | Index | Calls | Result |
|---|---|---:|---|
| Enabled | 0 | 32 | Success: enabled-state mask 7 |
| Enabled | 1 | 32 | Success: in-use mask 2, different from index 0 |
| Enabled | 2 / `0xffffffff` | 64 | Recovery vector 13, general protection |
| Cleared | All four indices | 128 | Recovery vector 6, invalid opcode |

All 128 clean/dirty RCX pairs have the same success/fault class; the upper
RCX bits remain unchanged and do not alter the index. Successful reads
zero RAX/RDX's upper halves. In every fault, Linux's recovery replaces RAX
with the vector while the entire RDX sentinel survives; that is the recovery
contract, not a successful XCR value. CR4 starts/ends at `0x350ef0` and the
cleared test value is `0x310ef0`. Every installed/restored full CR4, subsequent
XCR0, flag and CPU/context check passes. Task preemption count is 1; hard
counts are 65,537 (60 calls) or 65,538 (68), hard-IRQ mask 65,536. IRQ state
returns unchanged and page-fault-disable counts stay zero. No build warning,
guest WARNING/BUG, watchdog notice, timeout or assertion failure occurred.
The independent audit matches every exported field to 770 raw semantic
records, maximum message 274 characters. Exception error codes were not recorded.

What it teaches: instruction support, OS enable state and index semantics
are separate prerequisites. Index 1 is a runtime in-use subset, not another
copy of the enabled mask. Clearing OSXSAVE also changes the exception class
for an otherwise invalid index. The
[Intel XGETBV reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=592)
describes the control-bit requirement, optional index 1, low-ECX index and
cleared result parents. Frozen Linux
`b809cfaaf37b:arch/x86/mm/extable.c:ex_handler_fault()`, retained in raw source,
explains the vector returned in RAX. Preserve source initialization order,
index-specific reads and exception-table effects when lifting this operation.
No BPF program, verifier admission, JIT, boot handoff, FPU ownership change,
NMI protocol or XCR-write test ran; IRQ masking does not exclude NMIs.

Timing includes two CR4 writes, their reads, input/snapshot work, recovery
where needed and clocks. It is not standalone XGETBV cycles or a
compiled/native comparison. Task/hard medians are 39,705/39,885 ns on success,
44,090/44,650 ns for general protection and 54,520/55,410 ns for invalid
opcode. The overall maximum is 120,840 ns and largest
timer wait is 666,040 ns including the requested 500,000 ns delay. The CSV
retains every timing; virtualization and outlier causes were not traced.

Raw: `results/px3-xgetbv-control-state-20261010-01/`, 13 compressed files,
retained. This README is its analysis; [measurements.csv](measurements.csv)
contains all 260 key rows, 69,498 bytes. Existing guest image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. No canonical IR, BTF or image copied;
no whole-image batch ran.

Reproduce from the repository root with a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/xgetbv-control-state/run.py --out results/px3-xgetbv-control-state-<new-run>
python3 archive/experiments/proto/archive/native-abi/xgetbv-control-state/analyze.py --out results/px3-xgetbv-control-state-<new-run>
```
