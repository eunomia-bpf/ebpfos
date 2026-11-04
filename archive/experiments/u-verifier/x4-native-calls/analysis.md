# Checked ordinary Native calls

## Question

Can ordinary Native calls use their original C ABI while the upstream verifier checks their memory interface and preserves modeled resources across independently verified global functions?

## Setup

The matched KVM kernels use source `765d0570f91dbc992406fa83b8534f383e6f3583`. The baseline omits the Native-call rule. The candidate adds the complete memory-interface rule and its transitive resource repair, landed as `1b7666c5f37799f3b108c5a7c605bf1d44e77545`. The tested source pair is that base plus the recorded VERIFY2 changes; concurrent unrelated kernel changes are not claimed as tested by these images.

The prepared images and fixtures live under `/workspaces/verify2-inputs`, with one kernel build directory. They use the W2 small census configuration, Os and full LTO. `CONFIG_FRAME_WARN=4096` changes a host compiler warning, not a verifier budget. Image/config hashes are in [config.json](config.json); raw QEMU commands retain the actual guest settings. Boundary fixtures use Clang 18's BPF target. The unchanged Linux source body uses the project compiler and Native packager with LLVM 18.1.3; actual executable identities remain in the raw results.

Unsafe fixtures are load-only and never execute. Accepted fixtures execute with expected outputs. Separate KVM checks publish the unchanged Linux `tlb_remove_table_sync_rcu` body through the production entry link, wait for an actual RCU reader, and restore the original entry. Its Native `synchronize_rcu` callee remains trusted. The callx regression uses the existing upstream verifier and JIT.

## Results

| Focused check | Result |
|---|---|
| Matched baseline and candidate boundary fixtures | Pass |
| Direct and nested global resource consumption | Rejected |
| Explicit callback resource consumption behind a global | Rejected |
| Resource-free Native chains and callbacks | Execute with expected results |
| Pure globals while the caller holds a reference | Execute with expected results |
| Bounds, ownership, forged caller tags and hook/filter permissions | Reject unsafe controls |
| Linux RCU entry publication, execution and restoration | Pass |
| Existing indirect-call and JIT instruction checks | Pass |
| Raw diagnostic classification and Native storage fallback integration | Pass |
| Full make test | running; preceding run hit shared Lean/binding-test changes |

[Focused receipts](controls.csv) link to the retained raw output. Current coverage is measured and reported only by MEASURE under [measurement.md](../../../../docs/measurement.md). Earlier class diagnostic CSVs in this directory are historical; this report does not refresh them or derive current coverage from them.

The rule requires a complete kernel-owned Native memory interface. Zero-input scalar/void calls have a trivial interface; other providers need a valid `native:memory_contract` and matching argument facts. Caller BTF cannot create that promise. Arguments and results reuse the existing typed-call checker, including bounds and ownership restrictions. Registered kfunc hook/filter permissions remain in force. Prototype-only pointer results remain nullable and untrusted.

An immediate resource check alone missed a real composition bug: a caller held a reference or RCU protection and invoked an independently checked global wrapper around an implicit Native put or unlock. The preceding candidate admitted those load-only counterexamples; neither executed. The repair records held resources at global call sites and propagates visited Native effects through local calls and explicit callback addresses with a linear verifier worklist. It rejects incompatible global calls before acceptance and records C/D use in dependent functions. It does not enumerate indirect-call target sets or change runtime instructions.

Earlier failures remain visible. A broad prototype-only experiment admitted an undersized buffer and was discarded without executing it. A source-entry setup used reference-image numeric BTF IDs in different execution images; the corrected Linux run uses the existing loader's name lookup. A callx retry stopped on an existing scratch directory before boot. Full-test attempts also caught an obsolete storage-refusal expectation and shared Lean/binding-test edits. The current storage control checks emitted Native relocations and preserves source types on physical mismatch; it grants no fabricated typed binding. The full rerun retries only collection races, never assertion failures. Its status at landing is recorded in the table; the preceding interrupted run is a failure and is not presented as a pass.

## Limits

Native callees still carry mixed-tier assumptions about body safety, interface preservation, progress and original context discipline. C/D use is recorded; this is not an unconditional proof of every source execution. Finite KVM runs establish the reported admissions, rejections and execution results. They establish no current whole-image coverage or performance claim. All earlier failed and unsafe load-only attempts remain under `results/verify2-native-calls/`.

## Conclusion

The generic upstream verifier rule now preserves its modeled-resource requirement through independently verified global calls and explicit callbacks. The observed wrapper gap is closed, focused unit/KVM checks pass. The required full make test was run; its current status and earlier shared-checkout failures are recorded above. No runtime check, per-function exception, adapter, separate verifier, interpreter, JIT or code cache is added. Missing complete Native provider contracts remain trusted-tier failures and form the next claimed class.
