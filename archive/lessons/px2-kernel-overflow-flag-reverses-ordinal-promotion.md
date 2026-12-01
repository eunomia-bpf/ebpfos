# Linux's overflow flag reversed signed ordinal pointer promotion

A source type and a safe measured range do not determine generated induction
variables. The kernel's arithmetic options changed pointer formation and
verification work in this bounded control.

## What happened

On 2026-10-10 [e5c544d1](https://github.com/eunomia-bpf/ebpfos/commit/e5c544d1365b7ec1495024fbaa3033f54d057598), the [overflow-flags prototype](../experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/README.md)
keeps signed int command ordinals, odd-first paired countdown visits and bounds
31/32/33. Only entry compilation flags differ: default versus
`-fno-strict-overflow`, the option in the pinned [kernel Makefile](../../kernel/Makefile)
at line 1140. Native entries use the same respective flags; shared recurrence
bodies stay fixed. Clang 18.1.3/LLVM 18 BPF v3 runs in one actual KVM guest
reporting Linux 7.1.8 #10, with stock verifier, JIT and budgets unchanged.

[Saved output](../experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/loop-code.csv)
shows all three frontend signed additions lose `nsw`; optimized ordinal PHIs
stay i32, with two sign extensions before command addresses. Default output
promotes them to i64 and emits advancing-pointer loads at offsets -1/0.
The flag-enabled BPF advances scalar w9 and sign-extends both group indices
with left/arithmetic-right shifts by 32 before adding the map base.
Assigned optimized `inbounds` GEP instruction counts also drop from nine to zero.
This count excludes constant-expression operands and debug uses. The later
[annotation-scope correction](px2-inbounds-count-omitted-constant-expressions.md)
finds surviving constant operands in the signed-width/explicit-pointer
controls; an assigned-instruction count cannot establish their absence.

All six stock loads admit. Enabling the flag adds 24,823 processed instructions
at 31 and 113,695 at 32/33, nine BPF slots and 37 JIT bytes. Total states
fall by 759 at 31 and rise by 211 at 32/33; peak states fall by 97/28.
Both forms retain sixteen-byte frames and two static stack loads/stores.
Native entries shrink by sixteen bytes. All 3,168 BPF and 3,168 separate native
checks match an independent oracle, untimed. [Deltas and scope](../experiments/proto/archive/loops/bpf-loop-paired-overflow-flags/README.md).

Raw: `results/proto-bpf-loop-paired-overflow-flags-20261010/`; the linked
analysis and adjacent CSVs retain key data and compressed evidence remains.
No Linux function performance, full Kbuild equivalence or WK gain measured.

## Root cause

Applying this compiler option changed frontend arithmetic and pointer facts,
optimized induction width and final address formation. These are observed
output differences, not attribution to a particular LLVM pass. Successful
verifier logs contain final statistics only, so a particular pruning cause
remains inference. The guarded domain has no negative indices or overflow;
safe fixture behavior alone did not make the two compiler outputs equivalent.

## Options and trade-offs

The flag-enabled form respects the selected arithmetic options while growing
BPF/JIT text and processed work, keeping spills and shrinking native text.
Dropping kernel options to recover a default-flags result would change the
compilation contract. A next bounded test can keep this flag and widen the
ordinal; any general source change still needs actual range/wrap/effect reasoning.

Keeping the actual option costs no new compiler implementation and preserves Linux's arithmetic contract. Recovering pointer progress through a generic proven-width transformation needs range/effect analysis and compiler effort; a source-type substitution alone cannot justify it. This comparison changes no stock rule or budget and fits [Design P2/P3/P4/P6](../../docs/design.md) as bounded evidence. Lower peak states, smaller native text and less verifier work are separate performance questions; no cycles were measured.

## Decision and rule location

This remains a prototype fact under its README. [Design](../../docs/design.md) owns
faithful Linux semantics and stock admission; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns
execution evidence. Final snapshots do not prove every intermediate volatile
write, fault or concurrent effect.

## Notice it early

Compare actual build flags, frontend overflow/pointer facts, optimized widths,
address formation, spills and every state/work counter before extrapolating
from a C type or smaller native text.

## Related lessons

[Default-flags signed promotion](px2-derived-ordinal-restores-pointer-progress.md#px2-signed-ordinal-restores-pointer-progress), [wide ordinals with this flag](px2-wide-ordinal-keeps-kernel-overflow-flags.md), [annotation-count scope](px2-inbounds-count-omitted-constant-expressions.md), [reported branch operands](px2-disassembly-label-removal-ate-branch-operands.md).
