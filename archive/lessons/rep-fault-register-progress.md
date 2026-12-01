# A repeated store fault retained completed work and register progress

A machine instruction can fault after completing some of its iterations.
Its continuation needs the updated destination and remaining count together
with the memory effects, rather than a status bit alone.

## What happened

On 2026-10-10, [7c14160c](https://github.com/eunomia-bpf/ebpfos/commit/7c14160c0100a201730b9297ae963014be0a3562)
published the native observations, incomplete first export and adjacent CSV.
The [REP store prototype](../../experiments/proto/archive/native-abi/rep-stos-fault-progress/analysis.md)
ran 512 native cases / 256 hard timers on four-vCPU KVM. In all 128 partial
cases, `REP STOSQ` requested four words and faulted after storing two. Both
forward and backward cases left those stores visible, RCX=2 and RDI pointing
to the unmapped next word. The actual page-fault frame and returned registers
agreed; all 256 actual faults were nonpresent supervisor writes. Initial
unmapped destinations with count zero completed 128 times without a fault or
store. All mapped words, fill values and execution contexts matched.
[519-row key CSV](../../experiments/proto/archive/native-abi/rep-stos-fault-progress/measurements.csv).

Raw `results/px3-rep-stos-fault-progress-20261010-02/` retains the complete
checksummed archive, module, disassembly and observations. The earlier
`results/px3-rep-stos-fault-progress-20261010-01/` has an explicitly rejected
incomplete export; its exit zero supplies no case totals. Native GCC 13.3.0
and Linux `7.1.8-00269-gb809cfaaf37b-dirty #63` supplied this behavior. No BPF
admission or BPF execution was attempted.

## Root cause

The repeated instruction advances RDI and decrements RCX after completed
stores. The
[Intel reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=553)
explains the register state needed to continue at an interruption and skips
execution when count is zero. The measured AMD guest agrees in this bounded
case. The
[stock default exception-table handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c#L33)
redirects the instruction pointer; this entry does not restore initial
RDI/RCX or undo completed memory effects.

## Options and trade-offs

Returning only failure loses the remaining count and next destination.
Restoring initial registers would repeat completed writes; inferring that
all memory is unchanged would contradict these observations. Returning the
actual progress with explicit status preserves the observed contract at
additional compiler/result-lowering effort. A byte-loop substitute would
need separate evidence for source instruction granularity and fault effects.
These are compiler choices, not reasons to weaken stock pointer checks or
raise budgets. No end-state implementation or performance gain was measured.

## Decision and rule location

The prototype stays outside product code. [Design Compilation and KOperations](../../docs/design.md)
owns source-faithful machine operations; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns
honest execution evidence. This result exposes a progress requirement, not a
new verifier extension or authorization for arbitrary addresses. The typed
extent, word-to-byte units and result ABI still need their existing proofs
and compiler implementation.

## Notice it early

Compare memory, remaining count, destination and status after partial and
immediate faults. Include zero count at an unmapped address and both
directions. Capture exception-frame registers separately from software
continuation results. This experiment skipped the instruction after the
fault; it did not test remapping and resumption, NMI, MMIO or other element
sizes, and is not a universal fault-atomicity proof.

## Related lessons

[Word count and byte footprint](rep-word-count-versus-byte-footprint.md),
[nofault store prefixes](nofault-store-prefix-effects.md),
[direction flag and saved frame](interrupt-direction-flag-versus-saved-frame.md),
[serial tail loss](serial-poweroff-tail-loss.md).
