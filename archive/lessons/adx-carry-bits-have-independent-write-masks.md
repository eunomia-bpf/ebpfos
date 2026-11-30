# ADX uses two independent carry bits and preserves the other flags

ADOX reads and writes OF as unsigned carry, rather than signed overflow.
ADCX independently reads and writes CF. Both preserve the other arithmetic
flags, so a compiler cannot recompute all flags from each addition's value.

## What happened

On 2026-10-10,
[262e5820](https://github.com/eunomia-bpf/ebpfos/commit/262e5820fb6af711b5ebcf6d387f82f0f1b09298)
published the independent-carry native control.

The [prototype analysis](../../experiments/proto/archive/native-abi/adx-independent-carry-flags/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/adx-independent-carry-flags/measurements.csv)
record one real four-vCPU KVM guest on 2026-10-10: QEMU 8.2.2,
AuthenticAMD AMD EPYC 7R12, Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0.
Native ADCX/ADOX run at 32/64 bits on distinct destinations/sources, in
both orders, with eight boundary pairs and all incoming CF/OF combinations.
Flags are captured before, between and after both instructions. Task and
hard-timer contexts are measured; no compiled replacement or BPF admission ran.

All 256 cases / 128 timers finish; all result/flag/source/context checks
pass. Independent unbounded arithmetic checks 512 instruction results and
all intermediate/final flags. All 128 order pairs agree in both complete
results and final flags. The intermediate captures show only CF changing
after ADCX and only OF changing after ADOX, with the other five preserved.

ADOX's unsigned carry differs from the independently calculated signed
overflow in 144 cases. For `mask+1+OF`, its OF becomes 1 without signed
overflow; for `(sign-1)+1` with incoming OF=0, it becomes 0 despite signed overflow.
SF/ZF/AF/PF stay seeded throughout. Final ZF remains 1 with both results
nonzero in 64 cases. All 128 width-32 cases clear both upper destination
halves while preserving the sources' full register values.

## Root cause

The documented [ADCX](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=131)
and [ADOX](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=150)
contracts specify these independent updates. Faithful lifting needs separate
CF/OF state and an instruction-specific flag write mask; treating every OF
as a signed-overflow predicate can corrupt the next ADOX input. Inferring
ZF from the last result loses explicitly preserved state. These observations
support [Design Compilation/P4](../../docs/design.md) without changing verifier rules.

## Options and trade-offs

Recomputing ordinary-add flags from each result is simple but changes defined
CF/OF and preserved state, as the linked controls demonstrate. Carrying CF and
OF separately with opcode-specific write masks needs more lifter cases and may
emit extra scalar operations. Dropping a flag requires actual absence of live
uses; unchanged arithmetic results do not establish that. These choices must
preserve Linux's assembly contract under [design](../../docs/design.md). This native
experiment measures neither emitted BPF cost nor stock acceptance.

## Decision and rule location

Raw `results/px3-adx-independent-carry-flags-20261010-01/` retains compressed
inputs/logs, module, disassembly, original archive and audit. Its 258 raw
semantic records match the 261-row CSV. One pre-setup clock-watchdog notice
and the 3,309,260 ns maximum timer wait remain; their cause was not traced.
Both orders in both contexts have 40 ns medians including clocks, seed,
dispatch and captures around two instructions. These are not cycle or
native/BPF performance measurements. There are no build warnings, guest
BUG/WARNING, timeouts or extraction errors; the original gzip checksum passes.

Memory/aliased operands, repeated multiword chains, flag-consuming branches,
other processors and compiler replacements remain unmeasured. Faithful
machine semantics remain required by [design compilation](../../docs/design.md); no
product compiler fix or general proof is claimed.

## Notice it early

Seed all CF/OF combinations and noncarry flags, capture intermediate as well
as final flags, and compare both instruction orders. Include cases where
unsigned carry differs from signed overflow and preserved ZF disagrees with
the new result, as the linked CSV does.

## Related lessons

[Carry folding](carry-folding-loses-arithmetic-flags.md) and
[INC/DEC carry consumers](inc-dec-preserved-carry-reaches-next-instruction.md)
record other equal-result substitutions with changed live flags.
