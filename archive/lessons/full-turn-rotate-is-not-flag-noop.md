# A full ordinary rotate retained the value but changed defined carry

A value-only comparison cannot establish that a full ROL/ROR turn is a
no-op. In narrow forms, a nonzero masked count still selects a defined
carry bit even when its value movement reduces to zero.

## What happened

[c808525f](https://github.com/eunomia-bpf/ebpfos/commit/c808525f011650d16b6a3036e474339aee689ef6)
published these controls on 2026-10-10.

The [prototype analysis](../../experiments/proto/archive/native-abi/rotate-full-turn-flags/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/rotate-full-turn-flags/measurements.csv)
cover one real four-vCPU KVM boot on 2026-10-10: QEMU 8.2.2, AMD EPYC 7R12,
Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0. CL-count ROL/ROR execute at
8/16/32/64 bits with ten count slots, three inputs and both initial CF
values in task and hard-timer contexts. All 960 cases / 480 timers pass
value, defined-flag and context checks.

All 48 byte/word full turns retain the entire destination but select
ROL's low bit or ROR's sign bit as CF; 24 change CF. ROL8 of
`0xdecafbad12340001` by count 8, starting with CF=0, returns the identical
register with CF=1. The 24 observed OF changes in full-turn cases remain
unconstrained; four occur without a CF change. Only 20 full turns retain
all six observed arithmetic flags. All 312 masked-zero cases preserve
the six flags; 96 zero-step 32-bit forms still clear the upper half.

The value is independent of incoming CF in all 480 paired observations;
returned CF is also independent in all 324 nonzero-masked-count pairs.
Every SF/ZF/AF/PF remains seeded. All 312 masked-one cases match defined OF;
48 other one-step cases have multi-bit masked counts and unconstrained OF.
Median elapsed times are 30–40 ns including clock/flag instructions, not
cycle costs. All calls remain on CPU 1 and restore their observed context.

Raw `results/px3-rotate-full-turn-flags-20261010-01/` retains compressed
logs, module/disassembly, build inputs, commands and audit summary. The
complete archive passes its checksum; all 962 semantic records match the
964-row CSV. Independent bit-position permutation reproduces all results
and defined flags. No warnings or extraction failures occurred.

## Root cause

The masked count remains nonzero for narrow full turns, although reducing
it modulo the value width yields zero movement. Returned CF selects a value
edge bit in those cases. Inference: a value-only no-op fold would lose that
defined carry effect; no such compiler replacement was executed here.
[Observed controls](../../experiments/proto/archive/native-abi/rotate-full-turn-flags/analysis.md).

## Options and trade-offs

Folding by value alone saves operations but loses defined carry in 24 controls.
Retaining masked count for flags, modulo count for movement and width for
writeback requires more compiler state handling; no emitted replacement cost
was measured. Lifting to arithmetic or a permitted instruction operation must
preserve these defined effects under [Design Compilation/KOperations](../../docs/design.md)
and still meet unchanged stock verification. Requiring one observed multibit
OF value would invent a semantic constraint absent from these controls.
[Scope and alternatives](../../experiments/proto/archive/native-abi/rotate-full-turn-flags/analysis.md).

## Decision and rule location

Keep the masked count for flag effects and the modulo count for value
movement. The [Intel rotate reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=526)
selects CF from an edge bit whenever the masked count is nonzero, even
when value movement is zero. Eliminating the operation by inspecting only
the value would lose this defined effect. Undefined OF observations supply
no required replacement value or verifier bound.

[Design compilation](../../docs/design.md) owns faithful machine semantics; this
is native evidence, not a compiler fix or BPF admission. Immediate, memory,
high-byte, other processors and compiled replacements remain unmeasured.
The related [carry-rotate lesson](carry-rotate-mask-versus-ring-steps.md)
records a different state/count rule: RCL/RCR include incoming CF in the
rotated state, while ordinary rotates do not.

## Notice it early

Seed CF opposite to the selected edge bit and include full turns alongside
masked-zero aliases. Compare all register bits and defined flags, retaining
undefined OF only as an observation. [CSV](../../experiments/proto/archive/native-abi/rotate-full-turn-flags/measurements.csv).

## Related lessons

[Carry-ring reduction](carry-rotate-mask-versus-ring-steps.md),
[masked-zero shifts](shift-zero-flags-versus-full-register.md),
[upper-register bits](narrow-asm-input-upper-register-bits.md).
