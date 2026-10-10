# Linux's overflow flag reversed signed ordinal pointer promotion

A source type and a safe measured range do not determine generated induction
variables. The kernel's arithmetic options changed pointer formation and
verification work in this bounded control.

## What happened

The [overflow-flags prototype](../../experiments/proto/bpf-loop-paired-overflow-flags/README.md)
keeps signed int command ordinals, odd-first paired countdown visits and bounds
31/32/33. Only entry compilation flags differ: default versus
`-fno-strict-overflow`, the option in the pinned [kernel Makefile](../../kernel/Makefile)
at line 1140. Native entries use the same respective flags; shared recurrence
bodies stay fixed. Clang 18.1.3/LLVM 18 BPF v3 runs in one actual KVM guest
reporting Linux 7.1.8 #10, with stock verifier, JIT and budgets unchanged.

[Saved output](../../experiments/proto/bpf-loop-paired-overflow-flags/loop-code.csv)
shows all three frontend signed additions lose `nsw`; optimized ordinal PHIs
stay i32, with two sign extensions before command addresses. Default output
promotes them to i64 and emits advancing-pointer loads at offsets -1/0.
The flag-enabled BPF advances scalar w9 and sign-extends both group indices
with left/arithmetic-right shifts by 32 before adding the map base.
Optimized inbounds GEP counts also drop from nine to zero.

All six stock loads admit. Enabling the flag adds 24,823 processed instructions
at 31 and 113,695 at 32/33, nine BPF slots and 37 JIT bytes. Total states
fall by 759 at 31 and rise by 211 at 32/33; peak states fall by 97/28.
Both forms retain sixteen-byte frames and two static stack loads/stores.
Native entries shrink by sixteen bytes. All 3,168 BPF and 3,168 separate native
checks match an independent oracle, untimed. [Deltas and scope](../../experiments/proto/bpf-loop-paired-overflow-flags/README.md).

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

## Decision and rule location

This remains a prototype fact under its README. [Design](../design.md) owns
faithful Linux semantics and stock admission; [AGENTS.md](../../AGENTS.md) owns
execution evidence. Final snapshots do not prove every intermediate volatile
write, fault or concurrent effect. Related: [default-flags signed promotion](px2-signed-ordinal-restores-pointer-progress.md).

## Notice it early

Compare actual build flags, frontend overflow/pointer facts, optimized widths,
address formation, spills and every state/work counter before extrapolating
from a C type or smaller native text.
