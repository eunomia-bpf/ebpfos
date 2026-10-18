# A native observer can occupy the entry being replaced

The [WK call-span experiment](../../experiments/eval/agent-evolution/call-spans/analysis.md) admits all six compiled bodies and their fentry/fexit observers, yet every direct-entry switch returns EINVAL while a native fentry observer remains attached. No compiled spans from that failed boot are credited. The unchanged-image control detaches the native observer before publication, keeps compiled probes on their JIT targets, and reattaches native observation after restoration: all six switches then succeed. Both final observed and unobserved boots pass377 checks and24 entry-byte checks. [All attempts](../../experiments/eval/agent-evolution/call-spans/attempts.csv), [entry bytes](../../experiments/eval/agent-evolution/call-spans/entries.csv).

Inference: native tracing and direct replacement compete for this image's ftrace entry site. The frozen implementation's `entry_apply` uses the existing `update_ftrace_direct_add/del/mod` interfaces; body admission alone does not establish that the publication site is available. This is a measured coexistence restriction, not a verifier rejection or evidence that all tracing interfaces conflict.

Treat observation as part of the experiment's publication lifecycle. Remove the conflicting native observer before switching, restore native code before reattaching it, and preserve the refusal and code readbacks. Do not loosen the linker, verifier or kernel permissions to make the measurement attach. Detaching and recreating native probes also changes instrumentation placement; retain this limitation with the cost distributions.

Raw:`results/wk-call-spans-20261017T082506Z/`; failed and corrected source/tools, actual KVM receipts and JIT/journal exports remain compressed. AGENTS.md owns the evidence and safety requirements; this lesson adds no approval or provenance gate.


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
