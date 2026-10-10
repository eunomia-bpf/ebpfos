# XGETBV needs OS control state and index-specific semantics

The [native XGETBV prototype](../../experiments/proto/xgetbv-control-state/README.md)
ran 256 calls in one four-vCPU KVM guest, including 128 hard timers. Its
analysis cites `results/px3-xgetbv-control-state-20261010-01/`; the adjacent
[260-row CSV](../../experiments/proto/xgetbv-control-state/measurements.csv)
retains complete register/control-state results, vectors, contexts and timings.

XSAVE and optional XGETBV index 1 were supported. With CR4.OSXSAVE enabled,
index 0 returned 7 in all 32 calls and index 1 returned 2 in all 32. The
latter describes in-use state, not the OS-enabled mask. Invalid indices
2 and `0xffffffff` recovered with vector 13 in all 64 calls. Clearing
OSXSAVE changed every index, including valid 0 and 1, to vector 6 in all
128 calls. Nonzero RCX upper halves changed none of the paired exception
classes. Every full original CR4, XCR0 check, flag and context was restored.
No warning, timeout or semantic failure occurred.

The [Intel instruction reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=592)
distinguishes the OSXSAVE enable bit, index selection and optional in-use
subset. Linux's actual `EX_TYPE_FAULT` handler returned the vectors through
RAX. Frozen `b809cfaaf37b:arch/x86/mm/extable.c`, retained in raw source, writes
that field explicitly. Full RDX remained the original sentinel on faults,
whereas successful instructions cleared both result parents' upper halves.
Thus an exception continuation cannot be modeled as a successful zero read.

For compilation and bootstrap, preserve the source's feature/control-state
initialization before these reads, the chosen index and its exception-table
contract. CPUID capability alone does not make the read safe, and index 1
cannot be substituted with index 0's enabled mask or assumed constant across
FPU-state changes. This follows [design.md](../design.md)'s instruction and
bootstrap semantics; it adds no verifier rule. This was native AMD/KVM
execution, without BPF admission, boot handoff, XCR writes, FPU ownership
changes or an NMI protocol test.
