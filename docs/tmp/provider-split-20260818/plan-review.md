# Plan Review: atomic read/write provider split

## Disposition

**APPROVE for formal-model implementation only.**  Runtime UAPI and kernel work
remain gated on a canonical model plus counterexamples for every declared
premise-removal mutant.  The plan is paper-relevant and uses the current real
file assets, but it must not be reported as a runtime result before KVM.

## Review Round 1: topology atomicity

Initial proposal: stage reader and writer with two ordinary replacement
transactions and switch their routes independently.

**BLOCK.**  A crash or racing call between publications can observe reader-new /
writer-old or reader-old / writer-new.  Per-node refinement does not compose
when the graph itself has an externally visible mixed state.

Resolution: publish one immutable graph object under one epoch.  Pair grants,
candidate frontiers, role authority, and predecessor identity are validated
before the single route pointer changes.  Partial publication is not a legal
state in the canonical model and is a required mutant.

## Review Round 2: committed-writer failure

Initial proposal: update a read replica first, then execute the authoritative
writer, returning an error if either provider faults.

**BLOCK.**  A writer fault can leave the reader ahead with bytes that never
linearized.  Reversing the order still fails if the writer commits and the
reader faults unless visibility and recovery are defined.

Resolution: the writer commit is the only append linearization point.  Its
ordered delta is durable runtime state.  While the reader frontier lags, new
reads are gated and the syscall remains pending.  Reader recovery replays only
the missing suffix to a fresh signed reader; the writer is never replayed.
This admits a local failure state without admitting a stale application trace.

## Review Round 3: authority and native-semantics leakage

Initial proposal: reuse the same full read/write V2 descriptor for both
candidates and let route convention determine their roles.

**BLOCK.**  Route convention is not authority confinement.  It also gives no
signed evidence that a reader cannot be selected for append or that the pair's
authority is bounded by the predecessor.

Resolution: descriptors carry distinct roles, one pair/transition identity,
and role-specific capability sets.  Acquisition checks the role, and pair
publication checks authority union/subset and exact predecessor.  The nucleus
sequences and transports opaque deltas but does not decode bytes or implement
file semantics.

## Engineering Choice Review

- Shared mutable map: rejected for this experiment because it avoids the
  coupled-state theorem and needs a new program-specific map-write proof.
- Asynchronous best-effort replica: rejected because stale reads would weaken
  the declared POSIX-visible trace.
- Copying bytes in kernel C: rejected because it moves provider semantics back
  into the donor runtime.
- Writer plus synchronous, gated reader replica: accepted because it reuses the
  existing ordered-delta/recovery machinery and gives one explicit hard fault
  boundary with a small compositional rule.

## Remaining Boundaries

- The bounded model will not prove C/TLA correspondence, PKCS#7, SHA-256, or
  the BPF verifier.
- The first runtime cell splits one file operation interface, not the whole VFS
  or OS.
- A synchronous reader replica may be too costly; correctness evidence does
  not imply acceptable production overhead.
- Merge and N-way graph rewrites remain later experiments, but the pair model
  must be written so those are extensions rather than a new mechanism.
