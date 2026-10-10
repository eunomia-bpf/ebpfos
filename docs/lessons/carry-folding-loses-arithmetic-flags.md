# Carry folded into an operand lost flags while preserving every result

Replacing ADC/SBB with ADD/SUB after reducing the source plus incoming
carry to the operand width can retain the complete destination while
changing defined CF, AF and OF. Equal arithmetic results are insufficient
evidence for faithful assembly compilation.

The [prototype analysis](../../experiments/proto/carry-folded-operand/README.md)
and [adjacent CSV](../../experiments/proto/carry-folded-operand/measurements.csv)
record one real four-vCPU KVM guest on 2026-10-10: QEMU 8.2.2,
AuthenticAMD AMD EPYC 7R12, Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0.
Native register forms at 8/16/32/64 bits run in task and hard-timer contexts,
with ten boundary operand pairs and incoming CF 0/1. Both instructions
start from independently reseeded identical flags and destination values.

All 320 paired cases / 160 hard timers finish. All 640 native instruction
results and defined flags match the independent unbounded-integer analysis;
source and context checks also pass. Every pair returns the same complete
destination, but 128 differ in flags: 48 lose CF plus AF when all-ones plus
carry wraps, 48 differ in OF plus AF when sign-1 plus carry crosses the
sign boundary, and 32 differ only in AF when 15 plus carry becomes 16.
All 160 incoming-CF-zero controls agree. SF/ZF/PF agree in all pairs.

For byte `a=0,b=255,CF=1`, ADC and SBB return zero with flags `0x55`;
folded ADD/SUB return zero with `0x44`. For `a=0,b=127,CF=1`, ADC's
flags are `0x890` versus folded ADD's `0x80`, and SBB's are `0x91`
versus folded SUB's `0x881`. These executed controls expose unsigned,
signed and nibble-boundary facts lost by operand folding.

The [ADC](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=128)
and [SBB](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=592)
contracts define all six arithmetic flags. Faithful lifting needs the
original operands, incoming carry and width when computing CF/AF/OF.
The full-register effect remains separate: both width-32 forms clear their
upper half in all 80 pairs; byte/word forms preserve the higher bits.

Raw `results/px3-carry-folded-operand-20261010-01/` retains compressed
inputs/logs, module, disassembly, original archive and audit. Its 322 raw
semantic records match the 325-row CSV. One pre-setup clock-watchdog notice
and the 3,850,540 ns maximum timer wait remain; their cause was not traced.
Measured medians of 30–40 ns include clock/flag instructions and do not
establish cycle costs or native/BPF performance. There were no build
warnings, guest BUG/WARNING, timeouts or extraction errors.

[Design Compilation/P4](../design.md) requires these defined effects.
This is native evidence of a compiler trap, with no product fix, verifier
admission or LLVM replacement execution. Memory/immediate operands,
aliased registers, full multiword chains and other processors remain
unmeasured. The [full-turn rotate lesson](full-turn-rotate-is-not-flag-noop.md)
records another case where the destination alone hid an observable flag effect.
