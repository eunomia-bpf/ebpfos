# Caller bounds did not constrain an independently verified global loop

The [global loop-bounds prototype](../../experiments/proto/global-loop-bounds/README.md)
passed either a masked count (0–63) or constant 63 to an eight-slot unsigned
recurrence loop. In canonical stock KVM on 2026-10-10, both global versions
reached 1,000,001 processed instructions and 10,003 total/peak states.

The static masked-count version had identical emitted loop bytes but loaded
with 336 processed instructions and eight total/peak states. The static
constant version loaded with 327; LLVM had specialized its count into the
callee and removed that parameter, so that pair also changed instructions.
Two global source controls, with their own explicit guard or mask, loaded
with 332 processed instructions each and named global success. All four
accepted entries matched 2,048 native oracle cases each; rejects never ran.

Ordinary scalar global prototypes did not transport the caller's range into
independent verification. Static caller context and independent global
contracts are different proof boundaries, even for equal loop bytes. Splitting code into separately verified pieces can
therefore lose a bound established before the call boundary. This
experiment does not test a new scalar-range contract. The explicit source
guard/mask changes behavior for out-of-range callee inputs; imposing either
on arbitrary kernel code would violate source equality. Bounds must follow
source semantics rather than a convenient fixture limit.

Initial level-one logs filled 32 MiB buffers and returned ENOSPC while
retaining the instruction-budget failure. Statistics-only logging of just
the two rejected objects returned E2BIG with the same proof counts. Both
rounds are retained; see the existing [log-capacity lesson](px2-verifier-log-capacity.md).
This changed diagnostics only, not verifier rules or limits.

No product rule or Linux function admission is claimed. Function/global
verification boundaries remain in [design.md](../design.md); stock budgets
and semantic equality in [AGENTS.md](../../AGENTS.md). Raw:
`results/proto-global-loop-bounds-20261010/`, compressed.
