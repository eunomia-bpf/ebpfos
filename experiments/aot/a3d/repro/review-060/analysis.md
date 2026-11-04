# REVIEW-060: one feature-table binding

## Question and setup

The approved review row identifies two assembly overrides and a cache context
that still used canonical tables after `environment()` selected a matching
native capture. These defects remained at the November 4 HEAD. The same stale
context also existed in `hub_checks.scoped()`, which accepts a matching
`kernel_build`. This is the same input-selection defect in another consumer.

## Change

Both existing assembly consumers retain `environment()`'s feature binding.
Both existing context initializers digest the actual `P_X86_TABLE` and
`EBPFOS_ASM_FILES_FEATURES` paths from that environment, or record `None` when
the optional input is absent. Fresh-image runs therefore omit the unused legacy
source table. Historical environment selection remains canonical. No new tool,
helper, option, precompiler refusal or ordinary runtime operation was added.

## Results

The existing matching-image regression now exercises real `run_once()` and
`hub_checks.scoped()` context initialization, stopping at a mocked compiler
boundary. Its matching table and poisoned canonical table contain different
bytes. Before the fix, the test fails with a mismatched feature digest.
After the fix, all six existing cache tests pass. The extended test also changes
the matching table and removes it, observing the corresponding changed digest
and absent-input value. The earlier diagnostic missing-fixture and repeated
timestamp failures were test setup issues corrected before this final run.

## Limits and conclusion

These are focused host diagnostics of orchestration and cache identity. They
do not establish compiler, verifier, JIT, whole-rung A/B or workload acceptance.
The actual KVM feature-capture result for REVIEW-061 is recorded separately in
`../review-061/analysis.md`; it is not a KVM proof of feature-table selection.
The earlier attempt-8 process is no longer present and its parent log ends at
native build; no completed A/B result is claimed. The shared source tree still
contains other lanes' drafts. This fix uses only the owned context/override
hunks and expanded existing cache test; unrelated shared edits are preserved.
