# Decoded instruction bytes, verifier work and repeated effects: lessons review

This 2026-10-10 continuation completes ten individual lessons through fixed
source `e5511de6d35547b5889747198b18d875dd0a01a8`. It follows the
[read merges and completion delivery review](2026-10-10-lessons-merges-and-delivery-followup.md),
whose source remains `f92017066aa8152615da341dd6edc55edebd2605`.
Six missing index lines are added by hand. Two later owner publications are
included only for indexing at `bf10d9595d97d3c7ea78448e06e64bd1f69a6e57`.
No lesson/index generator, compiler build, verifier load or guest run is used
by this review. Other lanes' work remains theirs.

The adjacent [key data](2026-10-10-lessons-decoded-and-retried-followup.csv)
records inventory, reading, publication and documentation-check counts. Raw
review output is compressed under
`results/lessons-decoded-and-retried-review-20261010/` and is retained.
Historical experiment paths cited by lessons identify original runs, rather
than asserting that another lane's retired raw is still available.

## Source and reading scope

The fixed-source inventory contains 7,501 parent commits, including 4,443
dated October 6 or later; 13,178 history files, including 3,493 Markdown
documents; 32 idiom files; and 45 changes to `docs/design.md`. Their expanded
size including design revisions is 6,285,914,315 bytes. These are inventory
counts, not a claim that every byte was reread in this continuation. The
preceding review chain preserves the earlier full-history work.

This continuation reads all 53 new commit bodies, the complete prose of 16
changed data analyses (119 paragraphs), and the complete era-owner/idiom
delta patch. It also reads the changed M2 history paragraphs, the complete
relevant prototype reports and ten lesson records, the complete design, and
the applicable repository rules, index introduction and implementation status.
There are 76 changed history/idiom paths. Data INDEX/RETIREMENT membership is
inventoried separately from fresh analysis prose. No design or idiom revision
appears in this delta. Changed compiler source is read as the relevant patch,
rather than claimed to be a new complete source audit.

The compressed source inventory, full delta bodies, changed-analysis scope
and era-owner patch retain these boundaries. The reading checks do not turn
source inspection or recovered historical data into new execution evidence.
The [H1 source review](before-2026-10-problems.md) and
[H2 source review](2026-10-01-to-06-problems.md) keep their separate ownership.

## Ten completed lessons, in current-work order

| Kind | Individual record | Evidence and resulting distinction |
| --- | --- | --- |
| Compilation and lifting | [Encoded bytes require decoder refusal](../lessons/mc-byte-directives-need-decoder-refusal.md) | `3be84b8d` classifies emitted TPAUSE/XSHA256 and other unsupported encodings; parser acceptance is not instruction support. Seven host controls are diagnostics. |
| Compilation and lifting | [Function-unit IDs follow their input](../lessons/function-unit-ids-follow-the-input-module.md) | The original SHA PHE ID was 15484; a prepared-image ID selected SSSE3 instead. Corrected selection retains both real assembly refusals and claims no gain. |
| Verification model | [Static work and states diverge](../lessons/px2-static-pointer-dispatch-work-and-states-diverge.md) | The bound-35 static control uses 497,877 processed instructions versus global 576,971, while retaining more total and peak states. Equal JIT size supplies no cycle comparison. |
| Verification model | [Static pointer dispatch admits nine groups](../lessons/px2-static-pointer-dispatch-admits-ninth-group.md) | `c51f3cbe` admits static bound 36 at 654,630 processed instructions; the matching global caller stops at 1,000,001 before the callee starts. |
| Components and switching | [Completion retry repeats a pipe effect](../lessons/px1-completion-retry-pipe-effect.md) | `0021234d` retains 48 notifications: 16 notification-only transfers retry and repeat exact pipe output; 32 controls write once. Final result fields omit earlier effects. |
| Compilation and lifting | [BEXTR clipping and cleared carry](../lessons/bextr-start-clipping-and-cleared-carry.md) | `079d884b` retains both real KVM attempts: native versus shift/BZHI expansions have 144 value differences and 432 common flag differences among 896 pairs. |
| Compilation and lifting | [Parallel-bit compositions are projections](../lessons/parallel-bit-roundtrips-are-projections.md) | `e5511de6` records 1,536 native sequences; selected bits survive, discarded bits cannot be inverted, and arithmetic flags retain prior values. |
| Measurement | [Native word-array alias oracle](../lessons/native-word-array-alias-oracle.md) | `22b2f98c` recovers matching saved pairs with a recorded C aliasing violation; the later repaired-source note does not establish later execution. |
| Infrastructure | [Printk record limit](../lessons/printk-record-limit-truncates-case-fields.md) | The first BEXTR run retains all 896 case numbers but truncates every CASE at 1,021 characters; split CASE/TAIL output retains complete fields. |
| Infrastructure | [Concurrent raw removal](../lessons/concurrent-raw-removal-during-inventory.md) | `2178a9706` handles the observed `lstat()` disappearance, preserves prior publication records and makes no new retirement or freed-space claim. |

Each completed record contains the problem, dated evidence, cause, design
options and their trade-offs, current rule location, early diagnostic and
related lessons. Existing files already name these traps; no additional
duplicate trap is introduced. Compiler/interface implications precede older
or workload-specific observations. Native controls remain native controls.

## Other work reviewed and retained in existing lessons

The H1 delta extends the already published source mapping and distinguishes
the private IRQ marker from the later linker IRQ symbol. Its native fault and
stack checks do not establish the future compiled fault-handler closure. The
three pre-October topic summaries and their 99 mapped source problems remain
as the era owner consolidated them; this continuation does not regenerate or
undo that consolidation. [H1 review and mapping](before-2026-10-problems.md).

Recovered Q controls keep source IRQ context, descriptor encoding and actual
inverse obligations separate. Feature-fold inputs were incomplete in one
attempt; a debug-scope repair emitted two controls but left native-call or map
refusals. A small constant-return admission is not a whole-closure gain.
The evidence remains in the existing [first-failure lesson](../lessons/first-emitted-failure-attribution.md)
and [retained debug-scope lesson](../lessons/cloned-retained-debug-scopes.md),
with its original failed attempts and raw identities preserved by their owner.

The changed M2 paragraphs retain the completed `110731` baseline: 2,866
admitted and 2,659 closure-complete of 20,965. Active `132432` is not a completed
headline. Nested guest comparisons, fixture IDs, terminal debug-type size and
writable extent remain distinct; historical table recipes are not current
product generators. [M2 history](2026-10-10-m2-busybox-set-rounds.md),
[headerless tables](../lessons/headerless-result-tables.md),
[nested guest archives](../lessons/retained-archive-layout.md#nested-guest-log-archives).

Source-only read-only/merge controls retain unresolved writers and do not
establish a runtime atomicity proof or WK gain. Native alias recovery likewise
does not establish atomic concurrency. These are applications of the existing
[merge-binding lesson](../lessons/equal-storage-graphs-do-not-close-callback-merge.md)
and the native-oracle record completed above, rather than further duplicate
lessons. The approved typed-store extension remains held after the admitted
nullable-destination counterexample; this review changes no kernel gitlink,
compiler rule or admission headline.
[Typed-store facts](../lessons/typed-store-read-facts.md),
[nullable destination](../lessons/nullable-reload-is-not-a-valid-write-destination.md).

## Separate publication boundary and checks

The publication snapshot has 1,190 lesson files and 1,184 index lines before
the six manual insertions. Four missing lines refer to fixed-source lessons.
The other two refer to later owner publications:
[blank table separators](../lessons/blank-table-separators-are-not-records.md)
and [the eleventh static pointer group](../lessons/px2-static-dispatch-hits-work-limit-at-eleventh-group.md#px2-static-pointer-dispatch-eleventh-group-limit).
Their complete records are read for accurate index summaries only; their
later source changes and experiments are outside the 53-commit history delta.
Later concurrent additions are not silently counted as this fixed review.

Documentation validation checks 731 complete lesson structures and dated evidence,
index summaries, unique entries and surviving source/publication membership,
local links and anchors, referenced commits and historical Git paths.
Previously removed lessons or document targets are checked at their historical
revision and recorded as unavailable live. Retired raw is counted separately
and is not recreated. Foreign dirty lesson prose is checked at the named
publication revision. Exact counts and gzip checks are in the adjacent CSV
and compressed check records; these are documentation diagnostics. All 1,190
publication targets and 1,187 surviving fixed-source files are indexed once.
Four previously removed structure records are read at historical revisions;
two absent historical raw paths are recorded without asserting availability.
The eight compressed audit files pass gzip decoding, and the CSV is below 1 MB.

No canonical IR, BTF or image is copied, and no raw result is deleted. The
analysis and small CSV are committed and pushed before any future retirement,
as required by [AGENTS.md](../../AGENTS.md). The index is edited one line at a
time; the removed Markdown-writing helper remains absent.
