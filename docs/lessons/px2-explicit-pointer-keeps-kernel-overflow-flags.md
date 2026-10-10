# Explicit command-pointer progress survived Linux's overflow flag

An explicit current-command pointer emits a slightly smaller loop than the
wide ordinal's biased pointer while keeping `-fno-strict-overflow`. Neither
representation removes the spills in this bounded control.

## What happened

The [kernel-command-pointer prototype](../../experiments/proto/bpf-loop-paired-kernel-command-pointer/README.md)
compares a signed long unmasked ordinal with a volatile byte pointer at bounds
31/32/33, keeping odd-first paired countdown visits and the kernel overflow
option for all BPF and separate native entries. Shared recurrence bodies stay
fixed. Clang 18.1.3/LLVM 18 BPF v3 runs in one actual KVM guest reporting Linux
7.1.8 #10, with stock verifier, JIT and budgets unchanged.

All six loads admit. The pointer saves two BPF slots, five JIT bytes and eight
processed instructions at bound 31, with identical state counters there. At
32/33 it saves 2,259 processed instructions while total states rise by 184,
peaks fall by 17 and maximum states per instruction rise by two. Successful
logs have statistics only, no pruning explanation. Both retain sixteen-byte
frames, two static stack loads/stores and 657-byte native entries. All 3,168 BPF
and 3,168 native checks match an independent oracle, untimed.

[Code](../../experiments/proto/bpf-loop-paired-kernel-command-pointer/loop-code.csv)
keeps a pointer PHI for explicit progress and an integer PHI for the ordinal.
Both emitted loops advance map pointers by two. Explicit loads use offsets
0/1; ordinal loads use -1/0 from a pointer one byte ahead. Pointer unlinked
entry text/all relocations match the earlier default-flags pointer; ordinal
matches the preceding wide entries. Corresponding verifier counters reproduce.
This comparison does not establish loaded/JIT byte identity.

Raw: `results/proto-bpf-loop-paired-kernel-command-pointer-20261010/`; historical
references: `results/proto-bpf-loop-paired-kernel-ordinal-width-20261010/` and
`results/proto-bpf-loop-paired-command-pointer-20261010/`. The linked reports and
adjacent CSVs retain key data; compressed raw remains. No timing or WK gain.

## Root cause

Source representation changes the emitted pointer bias, initialization and
layout. This is output inspection, not identification of one LLVM pass or
verifier pruning mechanism. Variable pointer-progress GEP instructions remain
plain under the selected flag; fixed-address inbounds constant operands remain.
[Annotation scope](px2-inbounds-count-omitted-constant-expressions.md) distinguishes them.

## Options and trade-offs

The explicit form saves a small amount of BPF/JIT text and processed work,
without saving frames or native text. More total states coexist with less work
at 32/33. A general integer-to-pointer rewrite would still need actual Linux
range, wrap, lifetime and effect reasoning. Bounds 34/35/36 provide a next small
limit comparison; this fixture guard is no bound on Linux work.

## Decision and rule location

This remains a prototype observation. [Design](../design.md) owns faithful
source semantics and stock admission; [AGENTS.md](../../AGENTS.md) owns execution
evidence. Final snapshots do not prove intermediate writes, faults or concurrency.
Related: [wide ordinals with the kernel flag](px2-wide-ordinal-keeps-kernel-overflow-flags.md).

## Notice it early

Inspect the pointer bias and actual command loads, alongside initialization,
spills, text sizes and all work/state counters under the real compiler options.
