# Required incoming memory

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Mandatory fixed-bounds read requires a non-null object through the existing compiled-global memory contract | Pending WK; scoped typing changes 280 arguments in 268 of WK's 359 rejected functions | 2,048 separate native/eBPF KVM pairs, zero differences; 1,240 distinct results |

This extends U's shared nullability code with a **checked entry requirement**,
not an inferred source fact. The access must dominate every return. NULL
observations and unknown extents refuse; native/untrusted pointer identities,
qualifiers, existing bounds and writer proofs stay intact. No LLVM nonnull
assumption, pointer cast, kernel change, budget change or KOperation is added.

Baseline/candidate instructions match; typing is idempotent. Full object typing
for both leading LZ4 stream functions and `FSE_initDState` adds the missing
contracts with identical instructions. All 131 shared nullability controls pass.
The existing writer fixture's 54 declaration tags and executable sections match
between arms; its stale `union_writer` assertion fails on both, retained honestly.

The representative baseline rejects `mem_or_null`; the candidate verifies four
globals at 378 processed instructions under the unchanged million limit.
Maybe-NULL and undersized callers reject in KVM, executing zero cases; literal
NULL rejects during compiler preparation. The first byte-only control used an
older fault-safe ABI and did not exercise this rule; its evidence is retained.

LLVM 18.1.3; L1 image `11d33b167c3e`, separate native image `b068d04e3e74`.
No original load loop or full-image run was launched. [Key CSV](REQUIRED-MEMORY-20261013.csv)
cites compressed raw `results/v-required-memory-20261013/raw.tar.gz` members.
Saved-log matching includes one extra auxiliary failure, kept separate from the
359 root failures and from affected-function counts. WK supplies acceptance.
