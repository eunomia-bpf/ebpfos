# A native observer can occupy the entry being replaced

The [WK call-span experiment](../experiments/eval/agent-evolution/call-spans/analysis.md) admits all six compiled bodies and their fentry/fexit observers, yet every direct-entry switch returns EINVAL while a native fentry observer remains attached. No compiled spans from that failed boot are credited. The unchanged-image control detaches the native observer before publication, keeps compiled probes on their JIT targets, and reattaches native observation after restoration: all six switches then succeed. Both final observed and unobserved boots pass377 checks and24 entry-byte checks. [All attempts](../experiments/eval/agent-evolution/call-spans/attempts.csv), [entry bytes](../experiments/eval/agent-evolution/call-spans/entries.csv).

Inference: native tracing and direct replacement compete for this image's ftrace entry site. The frozen implementation's `entry_apply` uses the existing `update_ftrace_direct_add/del/mod` interfaces; body admission alone does not establish that the publication site is available. This is a measured coexistence restriction, not a verifier rejection or evidence that all tracing interfaces conflict.

Treat observation as part of the experiment's publication lifecycle. Remove the conflicting native observer before switching, restore native code before reattaching it, and preserve the refusal and code readbacks. Do not loosen the linker, verifier or kernel permissions to make the measurement attach. Detaching and recreating native probes also changes instrumentation placement; retain this limitation with the cost distributions.

Raw:`results/wk-call-spans-20261017T082506Z/`; failed and corrected source/tools, actual KVM receipts and JIT/journal exports remain compressed. CONTRIBUTING.md owns the evidence and safety requirements; this lesson adds no approval or provenance gate.


## Observer references outgrow a fixture's version count, October18

The [RT16-export resize experiment](../../experiments/rt-live/file-resize-analysis.md)
passes its file checks but initially retains the new graph after both task
views restore native. A fixture loop removes only versions0..6;version7's
observer is still a real owner. The common component loader now detaches all
loaded observer records,without an export/version count;the destructor and
new/preceding fixtures use it. Final observed and probe-free KVM boots each
show26→16→0 target IDs while workers remain alive. All156 graph observations
pass. The failed single-row retirement control remains;no hot call operation
or kernel lifetime rule is changed.

## Overlapping journals and observer expectations, October26

The [RT scheduler group check and CSVs](../archive/experiments/rt-linking/scheduler-group-20261026/analysis.md)
prepares an inactive journal for an entry already selected by another journal.
Preparation succeeds; conflicting activation returns EINVAL through this
image's stock ftrace path. The native-reservation overlap branch can return
EBUSY, so that branch's errno cannot stand in for the observed ftrace result.
The first complete 32-baseline attempt stops on the test's incorrect EBUSY
expectation after successfully selecting six deadline methods. Raw:
`results/rt-scheduler-group-20261026-09/`; its partial traces remain separate
from accepted paired results.

The next attempt selects 24 methods across deadline, RT and fair, and its
four workload windows finish their affinity, policy, pipe and child-exit
checks. Its identity client still requests an original, unpatched
`update_curr_fair` entry after that method has been selected. The client must
request the active version's address for that phase; accounting, original
runqueue, class-address and class-byte assertions remain in place. Raw:
`results/rt-scheduler-group-20261026-11/`. Both cases require correcting the
diagnostic's publication-state expectation, without loosening a kernel check
or attributing a failed observer assertion to source semantics alone.
