# Source-derived context and resource contracts

Correction, 2026-10-30 (REVIEW-003/004): the original source entry classifier
used named registration APIs and record/field conventions. Its successful
fixture checks did not establish generic physical entry-kind derivation.
That automatic-kind claim is withdrawn. The [review repair](../formal-f8-generic-entry-contexts/analysis.md)
removes those guesses and uses the shared binding inventory/table paths and
context closure. Unknown kinds retain every supported possibility. Controlled
fixture scopes and Native execution observations remain focused evidence;
actual kernel dispatch-site narrowing is still open. Historical execution and
resource-restoration results below are unchanged.

Question: can configured source supply entry contexts, resource summaries and
supported link-time certificates without per-function lists or added calls?

The existing Clang source-effects producer now emits ordered CFG operations,
source type users and entry bindings beside each configured compiler output.
The existing effects tool joins supplied units and propagates task, softirq,
hard-interrupt, NMI and boot contexts through recursive call graphs. A finite
must-state analysis handles source resource joins and loops. Direct calls bind
resource identities across units; release/reacquire remains a break in lifetime
protection. Complete supported summaries feed the existing context checker.
For F7's direct scalar subset, source users replace the supplied function list
and supply the resource/control protocol. Every emitted copy whose debug or
linkage name matches a derived source writer contributes its accesses. This
metadata selects no code tier.

Setup: [config.json](config.json) identifies Clang/LLVM 18, libbpf, the retained
Linux guest and prepared F8 module/controller. The current source tests build
the actual producer and join, compile real C inputs, compare their LLVM bodies,
and pass generated certificates through the existing C checker. Lean checks
the source-call closure and resource-state theorems. KVM uses the retained
historical named-root entry table with the real task/timer-softirq/hard-hrtimer
fixture and normal verifier/JIT. Inputs are retained below
`/workspaces/VERIFIER-inputs/build/f8-inputs`; they are not a fresh build of the
moving kernel checkout.

| Focused check | Result |
| --- | --- |
| Source bindings and cross-unit context propagation, including recursive calls | Pass |
| Configured-directory sidecars join once and preserve ordered CFG/type users | Pass |
| Metadata production preserves LLVM bodies | Pass |
| Shared compiler build commands and release-built source tools | Pass |
| Resource joins, loops and release/reacquire lifetime loss | Pass |
| Direct-call resource binding and supported certificates through the C checker | Pass |
| Ambiguous aliases and incomplete source resource facts | Retain unresolved obligations |
| F7 derives all direct scalar users and checks their protocol | Pass |
| Linked private writer copies contribute their complete write range | Pass |
| Generated private-writer contracts in KVM | Compatible range accepted; narrower invariant rejected |
| Lean context and resource-path theorems | Checked |
| Historical fixture entry labels and original context/resource restoration | Execution/restoration pass; generic automatic-kind claim withdrawn |
| Unsafe reference/RCU consumption and release/reacquire controls in KVM | Rejected after code loading; never executed |
| Pre-crash complete shared `make test` with the inherited core changes present, before the private-copy repair | Pass |

[Results](results.csv) records the focused verdicts and raw paths. New output
is retained in `results/verifier-f8-takeover/`. The first source-test retry had
a missing scratch parent and stopped in setup; the corrected run passes.
The post-restart full-suite retry stopped without an exit record. The queued full run was stopped under the maintainer’s updated rule: workstreams
run focused unit/KVM checks and the maintainer runs the full suite centrally.
Neither interrupted run is reported as passing. The restarted container initially lacked user-site Python packages and Clang
development headers. Dependencies now live directly in the existing virtual
environment; the focused source and original state-contract retry passes after
the headers are available. Each setup failure remains in the raw output.

A focused regression reproduced a real source-to-IR join bug: LLVM renamed
an internal writer during linking, and a single-name lookup omitted its wider
stores. The shared state-contract reader now checks every matching emitted
copy. The prior reader's incorrect range is retained in
`private-writer-before.log`; the corrected source regression and KVM checker
control pass. No new source or run-time guard is emitted.

Limits: the private-writer KVM control executes the existing C metadata
checker on generated source contracts; it executes no unsafe writer or BPF
body. The other KVM fixture derives its entry kinds from source, but still supplies
its lock, IRQ-save, RCU and reference contract explicitly. Automatic resource
summaries and certificates are checked by the current focused source/host
controls; this guest does not establish automatic resource derivation for
Linux as a whole. Explicit primitive declaration effects remain Native trust
premises. Unknown effects, recursive resource summaries, pointer aliases,
IRQ save/restore and reference-acquisition derivation remain open. The direct
scalar F7 proof does not cover arbitrary pointer flow. Lean assumes faithful
source roots, edges, identities and transfer rules; it does not verify the
producer. The reused KVM binary is identified separately from the current
host tools. No coverage or whole-image admission result is claimed.

Conclusion: the generic source graph, supported direct resource summaries
and checker integration are implemented and validated at the stated scope.
F8 remains open for complete automatic resource, interrupt and lifetime facts.
MEASURE retains ownership of current-image parity and coverage acceptance.
