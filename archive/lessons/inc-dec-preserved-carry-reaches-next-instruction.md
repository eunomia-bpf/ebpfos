# A preserved carry changed the next instruction despite equal counters

INC/DEC preserve incoming CF while ADD/SUB by one compute a new CF.
A replacement that returns the same counter can therefore change the
next carry-consuming instruction's result.

## What happened

On 2026-10-10,
[d1c06b86](https://github.com/eunomia-bpf/ebpfos/commit/d1c06b86f7079f30c75cf94818c66a335491631c)
published this native downstream-effect control.

The [prototype analysis](../../experiments/proto/archive/native-abi/inc-dec-carry-consumer/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/inc-dec-carry-consumer/measurements.csv)
record one real four-vCPU KVM guest on 2026-10-10: QEMU 8.2.2,
AuthenticAMD AMD EPYC 7R12, Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0.
Native register updates run at 8/16/32/64 bits with eight boundary inputs
and incoming CF 0/1, in task and hard-timer contexts. After each update,
PUSH/POP capture its flags without changing them, then a real ADCQ $0
uses carry to update a distinct receiver. Both paths are independently seeded.

All 256 paired cases / 128 timers finish. All 512 counter value/flag
checks, 512 actual ADC receiver checks and context checks pass. Every
complete counter agrees, as do OF/SF/ZF/AF/PF. CF differs in 128 pairs,
and their receivers differ in exactly those pairs: 112 incoming-CF-one
non-carrying ordinary updates lose the increment, while 16 incoming-CF-zero
wrapping/borrowing ordinary updates add one that INC/DEC did not supply.

For byte INC at 255 with incoming CF=0, both counters become zero,
but arithmetic flags are `0x54` for INC and `0x55` for ADD. Their ADC
receivers end in `0x42` versus `0x43`. DEC at zero with CF=0 returns
255 in both paths, flags `0x94` versus `0x95`, and the same receiver
difference. This is an executed downstream effect, rather than an
unexecuted prediction about a carry consumer.

## Root cause

The documented [INC](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=551)
and [DEC](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=385)
contracts preserve CF. Faithful lifting must carry that old bit through
the instruction while updating the other flags. A value-only arithmetic
rewrite needs the relevant flag to be dead; equal counter values do not
establish that. Full-register writes remain another obligation: all 64
width-32 pairs clear the upper half in both paths, while narrow forms
preserve higher bits. [Design Compilation/P4](../../docs/design.md) owns preservation.

## Options and trade-offs

ADD/SUB by one computes the right counter with familiar arithmetic lowering,
but changes a live carry input in the executed pairs. Preserving incoming CF
while updating the other five flags needs explicit instruction state in the
lifter. A value-only rewrite can be valid when carry is actually dead; proving
that costs use analysis rather than a counter comparison. Extra BPF scalar
code and stock acceptance remain unmeasured. The faithful choice follows
[design P4](../../docs/design.md), with no verifier or Linux semantic change.

## Decision and rule location

Raw `results/px3-inc-dec-carry-consumer-20261010-01/` retains compressed
inputs/logs, module, disassembly, original archive and audit. Independent
arithmetic checks every counter/receiver result; all 258 raw semantic
records match the 261-row CSV.
One watchdog notice occurs during the hard-timer phase and remains;
its cause was not traced. All sequence/context medians are 40 ns including
clock, seed/capture and ADC. These are not cycle or native/BPF measurements.
There are no build warnings, guest BUG/WARNING, timeouts or extraction
errors; the original archive's gzip checksum passes.

This native control is not a product compiler fix or BPF admission.
Memory/LOCK forms, aliases, flag-consuming branches, other processors
and compiled replacements remain unmeasured. [Design compilation](../../docs/design.md)
owns the source flag contract; this is a native control, not a compiler repair.

## Notice it early

Follow the candidate rewrite with an actual carry-consuming instruction under
independently seeded paths. Include ordinary and wrap/borrow boundaries so both
directions of changed carry are observed; check full registers and context too.

## Related lessons

[ADX](adx-carry-bits-have-independent-write-masks.md),
[carry folding](carry-folding-loses-arithmetic-flags.md) and
[full-turn rotates](full-turn-rotate-is-not-flag-noop.md).
