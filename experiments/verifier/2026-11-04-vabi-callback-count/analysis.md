# Typed callback/count entry protocols

## Question and generic repair

An original callback may be NULL when an unsigned count is zero, yet must be
callable when that count is nonzero. An unconditional non-NULL annotation
would discard that original valid input domain. Can the existing typed-call
boundary express and check the relation instead?

The shared compiler derives arg:nonnull-if-count:<source-index> for exact
typed callback formals used only as fixed ordinary C call targets. Under the
original nonzero unsigned count domain, every returning CFG path must
encounter a callback call. The two visited states per block record whether a
call has occurred; loops reach a fixed point, without truncation or a work
cap. LLVM ConstantRange proves only original comparison edges. No deeper
callee-chain target search or function/type-name rule is used.

The existing descriptor emits BTF metadata and records option B. It emits
neither instructions nor an LLVM nonnull assumption. Explicit roles, casts,
escapes, address spaces, incomplete signatures, varargs and operand bundles
retain their original checks. This step covers original unsigned 32/64-bit
Native count words; other source count forms remain unmodified.

The verifier validates callback and count BTF, source argument indices and
Native ABI placement. Every compiled caller must supply a matching typed
callable or literal NULL. A nullable callback requires every referenced count
to be proved zero. Every independent entry is checked under the equivalent
disjunction: **non-NULL callback with any counts, or nullable callback with
all selected counts zero**. Multiple counts and callbacks compose through the
existing state queue and budgets. Narrow stack counts retain their physical
padding: only their four defined bytes become known zero in the zero-count
alternative. No high word, pointer provenance, field authority, effect,
target set or lifetime is granted.

## Setup and E9 first

Config.json pins the immutable main SDK, paired preprocessed compiler inputs,
actual link commands, original frozen load IR, common fresh kernel and raw
receipts. The baseline substitutes the preceding producer into the same
translation unit. Both arms load the same candidate kernel, so an untagged
callback retains its preceding behavior. The minimal kernel is built from
the recorded kernel base plus the recorded common shared working overlay;
concurrent foreign exception-handling edits are excluded from the owned
publication patch. Ablation and PLT remain disabled. This is not a fresh whole
Native49/AOT image build or a six-number M2 measurement.

The source census covers all fixed C310 roots and identifies
uart_console_write as the current returning-path count-protocol match.
The source-derived rule is in the shared compiler, not the census script.

The composed E9 recipe completed before the whole-class replay:

| Uniform sample outcome | Before | After |
| --- | ---: | ---: |
| Verified / 250 | 3 | 3 |
| Trusted | 211 | 211 |
| Pipeline failure | 36 | 36 |

Each arm offered 271 configured canonical loads across the sample and extra
targets, with four unavailable extras retained in the 275-row CSVs. All
emitted objects are byte-identical. There are no new or lost sample
admissions. Memory became available and the original gated execution finished
before an attempted resumption; no running replay was interrupted or replaced.
The unused resumption invocation failed before reading inputs or launching a
guest. The kernel build retained the required memory preflight.

## Whole C310 replay and successors

All 212 original unsized-callback roots and 98 original callx-target roots
were replayed in both arms, including every pipeline failure: **620 attempts**.

| Outcome | Before | After |
| --- | ---: | ---: |
| Callx target refusal | 72 | 71 |
| Verified / 310 | 7 | 7 |
| Trusted | 268 | 268 |
| Pipeline failure | 35 | 35 |
| Native | 0 | 0 |
| Callback-data buffer restriction | 4 | 4 |
| Referenced/trusted argument refusal category | 4 | 5 |
| Native contract refusal | 120 | 120 |

**Newly verified 0; lost verified 0.** The cleared target is
uart_console_write. Its zero-based argument 3 gains the derived relation to
count argument 2. Its next exact rejection is **R1 must be referenced or
trusted**, on callback data, and it remains trusted. No ownership or Native
effect repair is credited.

This is the only canonical argument-tag change. All **310 executable-section
sets are identical**, and 309 whole objects remain identical. The remaining
71 callx targets, erased callback storage, operations-pointer provenance and
publication/effect/lifetime protocols remain open. T and variadic work stay
stopped.

## Focused validation and corrected attempts

The existing host harness passes **87 controls**, including original count
comparisons, 32/64-bit counts, call-path unions, loops, partial/zero-only
conditions, source roles and unsupported/erased/qualified forms. It checks
metadata idempotence, source-fact separation and instruction preservation.
No host test item was added.

The existing required-callback KVM check passes **60 paired load attempts** in
15.02 seconds. Before admits 2/30 callers; after admits 13/30. Eleven valid
count-protocol callers newly load, including unsigned wide counts, independent
callbacks, multiple counts per callback, unknown counts with a typed callable,
and stack-passed counts/callbacks. The 15 new protocol negatives and both existing negatives retain rejection:
NULL with nonzero/unknown counts, scalar data addresses and malformed
count/callback declarations. A nonzero 64-bit value whose low word is zero
still rejects a NULL callback, while the original explicit 32-bit conversion
to zero remains valid.

All 30 paired focused executable-section sets are identical. Five accepted
zero-count callers execute 256 inputs each with result zero: **1280 runs**,
with no Native callback executed. These are load/execution controls, not
canonical-function gains or component publication.

Two earlier attempts are retained. Reused fixture globals first caused
ownership collisions; helper-produced unknown counts and distinct fixture
storage removed that interference without changing map ownership. The first
entry partition also exposed missing precision ancestry for bounded Native
stack inputs. Merely marking their spill precise did not resolve it. The
final disjunction avoids an invented nonzero entry bound and represents the
zero alternative with ordinary known-zero stack bytes, preserving Native
padding. The final stack-positive and negative controls pass. The initial
outer/pytest log-path collision was also corrected; all raw guest matrices
and verifier traces survive.

## Cleanup and conclusion

No own running job or superseded unreferenced scratch was found initially.
After the kernel finished, its unused build tree was removed, reclaiming
**3988119552 allocated bytes**. After all replay jobs finished, byte-identical
completed products were hardlinked without removing named paths, and own
remaining scratch was deleted: **366886912 allocated bytes** more.

Total reclaimed this turn: **4355006464 allocated bytes**. Reusable inputs
occupy **11643744256 allocated bytes**, below 15 GB. No peer scratch or named
historical input was removed; no own job remains running.

The conditional callback requirement composes through checked ordinary
calls and actual Native ABI slots while preserving NULL-at-zero inputs.
It clears one real target refusal and exposes its callback-data successor.
