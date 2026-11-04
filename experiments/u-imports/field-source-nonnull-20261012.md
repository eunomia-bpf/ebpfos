# One source nullability proof for arguments and stored values

The field-write table now uses the same source proof as checked global argument
contracts. This repairs a real disagreement: an optimization-only LLVM
`nonnull` formal counted as a non-null field writer, while the argument rule
correctly refused it. On the identical counterexample input, the prior table
reported one non-null candidate and no maybe-NULL writer; the repaired table
reports zero candidates and one maybe-NULL writer. Neither version promoted
the field's effective read type. [Key data](field-source-nonnull-20261012.csv).

[The shared C++ proof](../../tools/componentizer/idioms/image_nonnull_arguments.h)
follows actual dominating NULL branch edges, checked BTF argument contracts,
closed caller/global-cell facts and bounded original object addresses.
Earlier source checks apply to each exact selected value. An AND on its true
edge or OR on its false edge preserves the appropriate operand implication;
constant Boolean inversion reverses it. The opposite edges and arbitrary XOR
do not imply non-null. A different load cannot reuse a previous load's guard.
LLVM optimization attributes and assumptions are not proof inputs. Integer,
poison and unknown pointer origins retain the existing refusals.

[The field tool](../../tools/componentizer/idioms/field_write_table.cpp) reuses
these facts for stores and normal-return address candidates. Physical assembly
calls and machine writers remain accounted. Its explicit `--complete-image`
option closes argument caller graphs only for the complete source image;
private definitions may close without it. Sequential constructor value and
write-footprint analysis is unchanged. Nine optimization-only normal-return
address claims are withdrawn; all ten exact source values still resolve.
No source instruction, NULL check, field read type, trust, lifetime or
publication state is added. Every actual call/store still satisfies L1's
independent pointer, type, address-space, lifetime and field-authority checks.

Raw output: `results/u-field-source-nonnull-20261012/`, compressed. The logs
record exact commands, return codes and source/image identities. The initial
argument test exposes the missed earlier branch; initial field tests retain
an LLVM-specialized private signature mismatch and an outdated select
expectation. Final controls preserve physical source/BTF signatures instead
of relaxing the matcher. Small control inputs and tables are archived in
`host-controls.tar.gz`; no canonical IR, BTF or image is copied.

Host results: **74 argument**, **36 field**, **25 constructor-return**,
**8 actual-constructor-call**, **5 shared-field identity**, **29 assembly**,
**13 argument-emitter**, and **56 cell / 9 integrated caller** controls pass.
Source instructions stay unchanged and inferred contracts are recollected
after a new NULL caller or writer. The field tool and source reader build.

The representative source has two genuinely nullable pointer producers. Their
original `a && b` branch protects a selected value, a private stack pointer
store and a separately verified global reader. The compiler finds three
argument facts and emits one actual global `arg:nonnull` contract, retaining
the existing untrusted role. Four-vCPU KVM with the fixture-free image
`537ff7025036` admits the source at **118 processed instructions / 11 states**,
with unchanged limits. All **2,048 checked source verdicts** and both input
words match a separately booted native Linux image `b068d04e3e74`. The source
checks the full 64-bit reader result and stored pointer equality; actual NULL
producer paths skip the guarded operations. These are private-storage
observations, without execution of a native kernel field writer or either
priority original. The fixture's field table still reports three unknown
writers, zero effective non-null fields and zero read promotions. One explicit
argument role appears only in a host control; product annotations added **0**,
U total **1**.

A read-only pass over canonical `linked-ir.bc` against the actual candidate
BTF reports **1,178 / 29,820 source pointer argument candidates**, in **12**
fixed-point rounds (previously 813). This is source evidence, not an admission
count. Its **1,643** pointer fields all remain effectively nullable; **99,336**
unresolved writers and **41,239** unresolved destination sites remain visible.
There are 499 store-site non-null address candidates and zero complete
non-null field candidates. No whole-image compilation/admission batch ran.

The priority fields remain open: `zone.per_cpu_pageset` and
`zone.per_cpu_zonestats` each have three resolved writes, two non-null address
candidates and one maybe-NULL allocation result; `prb_desc_ring.descs` and
`.infos` each retain a NULL initializer and two maybe-NULL values. Every field
still requires construction, linked/deleted state, publication, modeled
lifetime and every-writer checks. Actual allocation identity/extent is needed
before disjoint ring constructor arguments may establish a final field value;
nonnull formals alone do not prevent an aliasing initializer from overwriting
that field. Zone variable bounds and open physical callers also remain.

The latest preceding [WK scope](../../archive/history/wk-runs/wk-hubs-20261012T165427492809Z.md)
measures zero selected-hub admission gains on its older `5685a9928bbe` image.
Zone and ring retain their nullable-pointer rejections.

[Containing WK `1c60a5f0ffb5`](../../archive/history/wk-runs/wk-hubs-20261012T173333330477Z.md)
includes this compiler repair and checks thirteen real required units: thirteen
emit, five own bodies admit and four recorded closures complete. The fixed
selected-hub delta is **0/0/0**, with zero diagnostic changes, on the matching
comparison image/BTF `9534c876d19e`. Zone and ring still reject their nullable
pointers. This is containing feedback with no isolated attribution or U hub
gain. The [exact `15a39fb5e43f` controller](../../archive/history/wk-runs/wk-hubs-20261012T175109602189Z.md)
has since completed with the same thirteen units, five own bodies, four
recorded closures, fixed-hub 0/0/0 and zero diagnostic changes on that image.
