# A multiply's low product hid its high half and overflow rule

MUL and one-operand IMUL can return identical low products while differing
in the high product and defined CF/OF. For signed multiplication, a nonzero
high half can fit and a zero high half can overflow.

## What happened

On 2026-10-10, [c66bd7de](https://github.com/eunomia-bpf/ebpfos/commit/c66bd7de3f9955368f138fe4c5258167fefd74f5)
published this native control. The [prototype analysis](../../experiments/proto/archive/native-abi/multiply-full-product-sign/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/multiply-full-product-sign/measurements.csv)
record one real four-vCPU KVM guest on 2026-10-10: QEMU 8.2.2,
AuthenticAMD AMD EPYC 7R12, Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0.
Native one-operand register forms run at 8/16/32/64 bits, with ten boundary
pairs and two flag seeds, in task and hard-timer contexts. Complete RAX,
RDX and source registers are captured with nonzero unused input bits.

All 320 calls / 160 timers finish; all full product, CF/OF, source and
context checks pass. Every matched unsigned/signed pair agrees in the low
product, but 96 of 160 pairs differ in high product and 48 in CF/OF.
Signed IMUL has 64 high-nonzero calls that fit and 16 high-zero calls
that overflow. Independent Python multiplies signed integers directly,
rather than repeating the native C unsigned high-half correction.

Byte `255*255` gives unsigned `0xfe01` with CF=OF=1 and signed
`(-1)*(-1)` gives `0x0001` with CF=OF=0. Byte `255*1` has signed high
`0xff` while fitting; `127*2` has high 0 while overflowing signed width.
The [MUL](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=146)
and [IMUL](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=546)
contracts distinguish unsigned high-nonzero from signed sign-extension
equivalence. Lifting must retain that distinction and the full product.

## Root cause

Comparing the modular low result drops the high product and the signedness
needed for the overflow predicate. The executed pairs above distinguish those
facts. This is a source instruction contract; no existing compiler violation
is inferred from a native control.

The implicit register footprint also varies by width. All 80 byte calls
write AX and retain the whole RDX input; AH contains the high byte. Word
forms preserve higher bits of both RAX and RDX. All 80 dword calls clear
both upper halves; qword forms write both complete registers. A generic
two-register result model applied to byte MUL/IMUL would lose this footprint.
CF/OF are defined and agree in every call; SF/ZF/AF/PF are undefined,
recorded without assertions, and cannot become compiler facts from samples.

## Options and trade-offs

One modular multiply computes the low value cheaply, but cannot supply the
discarded high bits or signed overflow. A full-width product plus the correct
signed/unsigned predicate preserves all defined results at extra compiler and
potential BPF code cost; actual stock acceptance and performance are unmeasured.
A low-only rewrite can be valid if the high output and defined flags are
proven dead, requiring real use analysis. Making undefined flags match one
processor sample would add unjustified semantics. [Design P4](../../docs/design.md)
requires the defined instruction behavior without changing verifier limits.

## Decision and rule location

Raw `results/px3-multiply-full-product-sign-20261010-01/` retains compressed
inputs/logs, module, disassembly, original archive and audit. All 322 raw
semantic records match the 324-row CSV. The original gzip checksum passes;
there are no build warnings, guest BUG/WARNING, watchdog notices, timeouts
or extraction errors. All instruction/context medians are 40 ns including
clocks and flag setup/capture; the retained maximum is 900 ns. These are
not cycle costs or native/BPF performance measurements.

[Design Compilation/P4](../../docs/design.md) owns faithful instruction behavior.
This is native evidence, with no LLVM replacement execution, product fix
or BPF admission. Memory/aliased operands, immediate and two/three-operand
IMUL and other processors remain unmeasured. The report owns the native
control; [Design Compilation](../../docs/design.md) owns faithful future lifting.

## Notice it early

Capture the complete implicit register footprint and defined CF/OF, including
signed products with nonzero high halves that fit and zero high halves that
overflow. Retain undefined flags as observations only. The independent signed
integer oracle and the same-low/different-high pairs discriminate the trap.

## Related lessons

[Backend arithmetic](backend-overflow-libcalls.md) records a separate
compiler legalization boundary for checked multiply, not this implicit
register/flag control; [MULX input snapshots](mulx-input-snapshot-and-high-destination.md)
adds overlapping destinations, and [carry consumers](inc-dec-preserved-carry-reaches-next-instruction.md)
tests an actual downstream flag effect.
