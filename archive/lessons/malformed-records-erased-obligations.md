# Dropping malformed records turned missing calls into a success claim

An invalid metadata record must not disappear from the denominator of an execution claim. Otherwise zero unresolved sites can mean failed parsing rather than a complete program.

## What happened

The whole era-end [role-request derivation script](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py) still constructs its aggregate relocation dictionary with `if isinstance(record.get("instruction"), int)`. Non-integer records are omitted before the role's relocation list reaches the stricter classifier. Inference: the downstream repair cannot diagnose an obligation already discarded by this producer. No malformed aggregate, false artifact admission or guest execution is demonstrated here; the original inventory's zero malformed records remains unchanged.

The complete [c2049089 source/fixture patch](https://github.com/eunomia-bpf/ebpfos/commit/c20490899e808288213d21e66a1ed6c38098ea5e) preserves a legitimate non-call site as a separate positive control: a recorded call that the compiler inlined remains one counted `other` site, rather than being silently dropped. Its two-instruction byte fixture asserts classification and `resolved=True`; it performs no stock load and proves neither complete dependency closure nor executable behavior. The reported 2,017,695-record/390,434-layout scan is attributed host inventory evidence, with no adjacent raw path or independent recovery claimed here.

On 2026-09-24 [commit c2049089](https://github.com/eunomia-bpf/ebpfos/commit/c2049089) found classify silently skipping non-integer instruction records, shrinking projected calls to zero and licensing upstream_execution_claim_allowed. Negative indexes read the final instruction; Python booleans passed isinstance(int); malformed layout fields escaped as uncaught errors. The fix rejected these shapes with BindingError. Its scan found no malformed values in 2,017,695 retained relocation records and 390,434 layout entries, so no real artifact count changed.

## Root cause

Inference from the [era-end producer](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py): validating a final report's records was insufficient when an earlier transform filtered invalid source coordinates out of the collection. Legitimately excluding a call outside the selected closure requires knowing its actual source site; a non-integer coordinate does not establish that exclusion.

The parser conflated invalid input with an absent obligation and relied on language integer/index behavior instead of the report’s coordinate domain.

## Options and trade-offs

Reject malformed source coordinates before converting or selecting relocation records, then retain valid calls according to the actual selected closure. That requires small orchestration effort and protects the observed denominator bug; rechecking only the shortened final list cannot recover missing evidence. This is a proposed repair of the [remaining producer gap](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py), not a run or new product gate. It changes no Linux behavior or verifier budget and measures no performance benefit.

Rejecting malformed coordinates while retaining a valid transformed site preserves the obligation denominator without forcing every source call to survive as a machine call. Requiring every record to identify a final call would reject legitimate inlining; accepting any non-call shape as complete execution would overstate this classifier's scope. Today's C++ LLVM compilation/linking must preserve the actual source effects and callee closure under stock admission. The [host fixture](https://github.com/eunomia-bpf/ebpfos/commit/c20490899e808288213d21e66a1ed6c38098ea5e) establishes no Linux differential or runtime-speed result; [Design Compilation and Measurement](../../docs/design.md) owns those separate obligations.

Skipping records is convenient but invents completeness. Rejecting malformed records adds small orchestration effort and catches the observed reporting bug. Valid inlined sites must still be accepted according to their actual bytes. This protects claim honesty without adding a kernel provenance gate; it changes neither Linux semantics nor stock admission and establishes no speed result.

## Decision and rule location

The strict classifier repair is recorded as complete in its own scope. The era-end producer's filtering remains an inferred, historically **open** gap in this retired route; [Design Compilation/Measurement](../../docs/design.md) and [AGENTS.md](../../AGENTS.md) require complete dependencies and honest observations today. [Remaining source filter](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py).

[AGENTS.md check hygiene and execution evidence](../../AGENTS.md), [design Measurement](../../docs/design.md). The parser defect was repaired; retired reports do not establish current closure.

## Notice it early

Put the malformed coordinate in the original aggregate input, not only in the classifier's final input, and follow whether it survives each selection/conversion. Distinguish an omitted invalid record from a valid source call outside the chosen closure. This is an unexecuted proposed control for the [era-end filter](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/scripts/derive-successor-role-requests.py).

Keep a valid transformed/inlined site in the totals alongside malformed-index negative controls. A parse failure, zero obligations and one valid non-call record are distinct outcomes; do not promote the last two to a stock load or execution result. [Committed controls](https://github.com/eunomia-bpf/ebpfos/commit/c20490899e808288213d21e66a1ed6c38098ea5e).

Use negative, boolean, missing and nonnumeric indexes as controls. Preserve invalid-record failures separately from zero-count results.
