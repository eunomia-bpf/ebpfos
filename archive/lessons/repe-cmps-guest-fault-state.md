# Repeated comparison faults retained the last equal flags in this guest

A repeated instruction's pointer/count progress does not by itself identify
its fault flags or failing operand. Measure those outputs separately on the
platform whose source behavior the compiler must preserve.

## What happened

On 2026-10-10, [ea2e31e8](https://github.com/eunomia-bpf/ebpfos/commit/ea2e31e823cd48df30612af78b06ca36f15f4a0a)
published the failed oracle expectation, subsequent observations and CSV.
The [REPE CMPSQ prototype](../../experiments/proto/archive/native-abi/repe-cmps-fault-flags/analysis.md)
seeded arithmetic flags `0x95` or `0x40` before equal comparisons. The initial
four-vCPU KVM run expected fault flags to restore the seed, following Intel's
reference. Both module initializations failed that assertion at their first
partial fault: the frame and continuation contained `0x44`, the last equal
comparison's flags. Each stopped at 49 cases; guest exit was 1. The failed
source, 98 cases, original error and independent watchdog notice are retained.

The subsequent diagnostic observed fault flags while preserving the exact
instructions/fixtures and all progress/context/memory checks. Its 640 cases /
320 hard timers include 192 partial faults returning `0x44`, 192 immediate
faults retaining initial flags, and 64 zero-count unmapped calls retaining
initial flags without a fault. All frames match continuations; partial RSI/RDI
advance 16 bytes in the chosen direction and RCX=2. All mapped words stay
unchanged. All 128 both-invalid comparisons select the destination guard,
while the earlier [MOVSQ control](../../experiments/proto/archive/native-abi/rep-movs-fault-side/analysis.md)
selected the source. Both comparison operands fault as reads (code 0).

The [750-row CSV](../../experiments/proto/archive/native-abi/repe-cmps-fault-flags/measurements.csv)
and analysis cite `results/px3-repe-cmps-fault-flags-20261010-01/` and
`results/px3-repe-cmps-fault-flags-20261010-02/`. Both original archives pass
their full gzip checksums. Native GCC 13.3.0, Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63` and an AMD EPYC 7R12 KVM guest supply
this evidence; there was no BPF admission or compiled BPF entry.

## Root cause

The measured partial-fault flags reflect the last completed comparison.
The [Intel September 2016 reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=553)
(p. 4-551) describes initial EFLAGS restoration on REPE/REPNE CMPS/SCAS
faults. Applying that statement as this AMD/KVM guest's oracle caused the
observed assertion failure. This record does not explain the discrepancy:
Intel hardware, bare-metal AMD and host-KVM instruction/fault handling were
not tested. It claims neither a processor erratum nor an Intel manual defect.

The [default Linux handler](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/mm/extable.c#L33)
redirects IP without modifying arithmetic flags or progress for this entry.
Disassembly confirms that the tested continuation's MOV/JMP/PUSH/POP sequence
preserves flags. Real fault frames already contain the observed values.

## Options and trade-offs

Forcing initial flags would fit the borrowed expectation but contradict these
saved results. Treating every repeated instruction like MOVSQ would lose
comparison flags and the measured different fault side. Keeping the operation
unsupported preserves the open compiler obligation. A future single-instruction
machine operation needs an explicit platform contract for flags, operand
accesses, pointer/count progress and source exception continuation; a split
comparison loop requires its own equivalence evidence. This costs compiler
and measurement work, not weaker pointer checks or larger verifier budgets.
No product implementation or performance gain was measured.

## Decision and rule location

The experiment remains outside product code. [Design P4 and KOperations](../../docs/design.md)
own source fidelity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful failures and
execution evidence. The final diagnostic's passing checks do not turn the
initial assertion into a pass or prove behavior on another platform.

## Notice it early

Seed flags distinct from equal-comparison outputs. Compare armed, fault-frame
and returned flags under partial, immediate, mismatch and zero-count cases.
Check both operands' actual fault addresses rather than only the read/write
code. Keep manual expectations separate from measured results and preserve
failed source before changing a diagnostic oracle. Other repetition modes,
sizes, resumption, MMIO and NMI remain untested here.

## Related lessons

[REP copy fault side](rep-copy-fault-side-and-dual-progress.md),
[REP store progress](rep-fault-register-progress.md),
[exception-table types](exception-table-types.md),
[BusyBox failed-init retry](busybox-insmod-retries-failed-module-init.md).
