# Explicit command-pointer progress survived Linux's overflow flag

An explicit current-command pointer emits a slightly smaller loop than the
wide ordinal's biased pointer while keeping `-fno-strict-overflow`. Neither
representation removes the spills in this bounded control.

## What happened

On 2026-10-10, [588ae06e](https://github.com/eunomia-bpf/ebpfos/commit/588ae06eda7b5864c53bd66114f569aa0ab79b94)
published the [kernel-command-pointer prototype](../experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer/README.md). It
compares a signed long unmasked ordinal with a volatile byte pointer at bounds
31/32/33, keeping odd-first paired countdown visits and the kernel overflow
option for all BPF and separate native entries. Shared recurrence bodies stay
fixed. Clang 18.1.3/LLVM 18 BPF v3 runs in one actual KVM guest reporting Linux
7.1.8 #10, with stock verifier, JIT and budgets unchanged.

All six [loads](../experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer/admission.csv) admit. The pointer saves two BPF slots, five JIT bytes and eight
processed instructions at bound 31, with identical state counters there. At
32/33 it saves 2,259 processed instructions while total states rise by 184,
peaks fall by 17 and maximum states per instruction rise by two. Successful
logs have 178-byte statistics only, no pruning explanation. Both retain sixteen-byte
frames, two static stack loads/stores and 657-byte native entries. All 3,168 BPF
and 3,168 native checks match an independent oracle, untimed.

[Code](../experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer/loop-code.csv)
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

Keeping the wide ordinal retains an integer source representation and already
emits pointer progress, with slightly more BPF/JIT text. Explicit progress saves
two slots/five JIT bytes and the recorded processed work, without saving frames
or native text. More total states coexist with less work at 32/33; these counters
are not execution latency. A compiler-wide integer-to-pointer rewrite would need
actual Linux range, wrap, lifetime and effect reasoning, at greater analysis
effort than this source fixture. Its positions 0–32 and final progress at most
33 stay within a 256-byte array, and BPF/native keep the kernel overflow flag.
Removing that flag or changing real source bounds is a different contract.
Preserving source behavior and the stock budget fits [Design P2/P3/P4/P9](../../docs/design.md);
the bounded observations alone justify no general rule. Bounds 34/35/36 are a
proposed next control at this source revision, not a measured result here.

## Decision and rule location

This remains a prototype observation. [Design](../../docs/design.md) owns faithful
source semantics and stock admission; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution
evidence. Final snapshots do not prove intermediate writes, faults or concurrency.

## Notice it early

Inspect the pointer bias and actual command loads, alongside initialization,
spills, text sizes and all work/state counters under the real compiler options.

The report's above-bound return paths are not executed by the differential
control. Its independent 4,096-case oracle, valid-input comparisons and final
map snapshots have that scope; no intermediate-write, fault or concurrency
proof follows from final values.

## Related lessons

[Wide ordinals with the kernel flag](px2-wide-ordinal-keeps-kernel-overflow-flags.md),
[command pointers retaining spills](px2-paired-command-pointer-keeps-spills.md),
[annotation-count scope](px2-inbounds-count-omitted-constant-expressions.md),
[proof work versus state counters](px2-loop-exit-proof-work-versus-states.md).
