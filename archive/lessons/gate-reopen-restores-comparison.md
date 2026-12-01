# Reopening a gate restores an earlier comparison value

A closed bit and active-call count record the current entry condition, not
the publication generation at which a caller read them. The
[entry closure race](../../experiments/proto/archive/runtime/entry-close-race/README.md)
measured this distinction with actual compiled helpers and the stock JIT.

In `results/proto-entry-close-race-20261011-01/`, a caller read zero and paused
before permit acquisition. Closing the gate changed the word to the closed
bit; all 16 waiting compare/exchanges failed while it stayed closed, with no
helper execution. Closing and reopening restored zero. All 16 waiting
compare/exchanges then succeeded and executed new/new helpers. Sixteen
unchanged-open controls executed original/original. Separate native Linux
static-call runs matched all 48 cases and 80 completed bodies per guest.
Locals, counts and gate checks had zero errors; 97 stock loads admitted with
unchanged budgets. [Analysis and CSVs](../../experiments/proto/archive/runtime/entry-close-race/analysis.md).

This is not an observed corruption: admission after reopening uses the new
helpers, and the fixture caches no old state before acquiring its permit.
The trap is treating the earlier open read as a version decision, or treating
zero permits as proof that the stable entry prelude has returned. That prelude
was still executing on another CPU while the helper bindings changed.
Its code and map stayed loaded; no retirement claim follows.

Version-specific state obtained before a permit needs its own lifetime and
consistency argument. The subsequent [state-read control](state-read-before-permit.md)
measures a scalar sample: 16 early reads supply old state to new helpers,
while 16 after-permit reads supply new state. Pointer lifetime and layout
migration remain unmeasured. No epoch
counter, gate rule or product change is adopted by this prototype. Existing
switching obligations remain in [Design Safety](../../docs/design.md); prototype
scope remains in [CONTRIBUTING.md](../../CONTRIBUTING.md).

Related: [closing does not complete admitted calls](px1-entry-gate-existing-sleepers.md),
[separate binding publication](multi-export-publication-failure.md).
