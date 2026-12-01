# The suffix rule redirected its own backing name

A broad pathname transformation can apply to its own target names. A successful visible-path redirect can coexist with a failing direct backing read, confusing diagnosis of the selection rule.

## What happened

The [June 15 parent-policy implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w4-parent-scoped-cache-policy-implementation.md) records parent-policy load success followed by ENOENT in attached_visible_match. Switching from a separate parent map to one wildcard map did not fix it. Diagnostic counters under `results/phase1/20260615T-w4-parent-debug-poc/` showed eight parent-key hits and eight redirects: the visible lookup reached foo.local, but the checker’s separate expected-backing open rewrote foo.local to foo.local.local. Passing names already ending in .local repaired the witness; `results/phase1/20260615T-w4-parent-final-poc/` passed. Temporary counters were removed from the final performance path.

## Root cause

The selector included transformed backing names as well as visible names. The report directly identifies the checker’s second lookup; this is not evidence that one kernel lookup recursively rewrote the same name twice.

## Options and trade-offs

Excluding the declared backing namespace is a small repair for this suffix fixture. Typed visible/backing object selection can express stronger semantics at greater ownership and mapping effort. Merely changing map organization leaves the selection defect intact; ignoring the comparison error would lose the content oracle. Today’s compiled Linux must preserve the intended lookup/effect protocol within stock-admitted code, rather than importing the old custom hook. Instrumentation diagnoses dispatch and does not itself establish speed.

## Decision and rule location

The historical suffix policy passed backing names through and retained narrow workload scope. [Design P4/Measurement](../../docs/design.md) owns faithful observations; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the compiled architecture.

## Notice it early

Exercise both the visible name and its backing name under activation. Observe selection separately from target access, and check transformations against the names their own implementation creates.
