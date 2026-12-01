# Pointer type recovery stalled on an anchored loop

A type-recovery fixed point can discover nothing when a loop PHI needs its backedge's type and that backedge is loaded through the PHI. A real source anchor exists, but requiring all facts before deriving any creates an analysis cycle.

## What happened

The [complete 2026-10-06 report](../history/toolchain-before-end-state/v-native-read-trials/BTF-LOOP-POINTER-FACTS.md) records [c2ef0bbb](https://github.com/eunomia-bpf/ebpfos/commit/c2ef0bbb). In `anon_vma_interval_tree_insert`, an `rb_node` root-field load anchors a PHI whose backedge reads selected child fields. Recovery privately hypothesized the known incoming BTF type and offset, checked every edge under it, and published only complete agreement. Selected addresses could differ only when their loaded pointee facts agreed exactly. Unknown inputs, unresolved nested cycles, narrowing, atomics and mismatched types/tags/offsets remained unsupported; source NULL guards remained.

Fifteen analysis applications across nine roots enabled four additional container reads and changed two executables. Paired four-vCPU KVM remained 790 built/22 accepted, with zero target admissions; two first container errors became store-ending failures. Composition exercised 20 unchanged providers in 1,895 calls with native-equal BusyBox output, supplying no coverage gain. Host checks included 2,000 allocated differential chains and negative backedges. Raw: `results/v-loop-pointer-facts-6531-20261006.tar.gz`. An initial fixture assumed two PHIs, but a nullable join added another; its correction checked every PHI in the proved functions.

## Root cause

The analysis depended on a topological order that cyclic SSA cannot provide. Equal pointee types behind selected field addresses were also lost by requiring equal field-address offsets.

## Options and trade-offs

Leaving the cycle unknown is safe but misses valid source descriptions. Assuming a type from one edge without checking the others is unsound. An anchored hypothesis with complete edge validation requires compiler analysis and negative controls; it preserves original loads and guards. It establishes descriptive storage facts, not lifetime, allocation bounds, trust or write permission, and does not replace stock verifier analysis. General cycles need a supported analysis rather than optimistic tags. Today's [typed-memory design](../../docs/design.md) needs complete descriptions plus separate authority; no performance or admission improvement follows from this experiment.

## Decision and rule location

[Design memory and Compilation](../../docs/design.md) separate compiler descriptions from verifier-checked capabilities; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids a project verifier. Validate every incoming edge before publishing a type fact, retaining unknown when analysis cannot finish.

## Notice it early

Inspect a PHI's known entry anchor and unresolved backedge together. Test unknown/conflicting edges, NULL values versus NULL load addresses, narrowed casts and atomics. Count recovered reads separately from actual stock admissions.

## Related lessons

[Debug type recovery](debug-type-recovery.md), [value flow versus control dependence](value-flow-versus-control-dependence.md), [loaded pointer provenance](loaded-pointer-is-scalar.md), [typed-memory model](typed-memory-model.md).

## Cyclic memory-effect views, 2026-10-15

The [SC cyclic NULL-span comparison/CSV](../archive/experiments/sc-static-calls/CYCLIC-NULL-SPANS-20261015.md)
finds another cyclic source obligation: an exact selected-pointer guard can
exclude NULL, but a backedge's callback declaration need not dominate the
current iteration's use. The initial candidate accepts that overlay and fails
the new compiler control. Before excluding NULL, the corrected rule retains
all ordinary/effect views on cyclic leaves and merges as additional span
restrictions; it infers no previous-iteration branch fact. All 16 controls and
the existing suite pass. An initial 33-byte "overrun" expectation was inside
the actual 40-byte data member; corrected 169-byte overrun and 41-byte callback
crossing controls refuse. The full 464-function source comparison reduces
unknown stores 698→692 with unchanged identities and operands, not admission
or execution. Failed controls, the interrupted broader diagnostic and paired
outputs remain in `results/sc-cyclic-null-spans-20261015/evidence.tar.gz`.

## Contextual non-null facts and test anchors, 2026-10-15

The [SC contextual-span comparison/CSV](../archive/experiments/sc-static-calls/CONTEXT-NONNULL-SPANS-20261015.md)
checks the complete 57-store/20-function NULL-refusal group. LLVM 18 proves
selected pointers nonzero at seven uses without a direct guarding
comparison; all 38 examined contexts retain `null_pointer_is_valid`. Use that
source fact only to exclude literal NULL, retaining every surviving input,
cyclic storage view, callback overlay and extent. A logically nonzero negative
compound condition remains unproved by this LLVM query and stays unresolved.
Twelve new controls and the full object suite pass; baseline fails the positive.

The new query exposed a cyclic test's unconditional pre-guard store through
the nullable pointer. That marker itself supplied a non-null inference where
NULL was invalid, so the opposite-edge negative failed. A comparison that
accesses no memory restores that negative. Acyclic controls also use a pure
anchor and retain the kernel's null-valid attribute. The initial return-value
cast build error, failed expectation, anchor failure and corrected checks
remain under `results/sc-argument-domains-20261015/evidence.tar.gz`. The full
464-function pair removes nine unknown stores across five functions; identities
and operands stay unchanged. No admission or execution gain is claimed.
