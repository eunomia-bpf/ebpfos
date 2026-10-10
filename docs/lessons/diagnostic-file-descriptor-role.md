# A runtime query used the admission descriptor

An admission handle and a control-device descriptor can both be valid file descriptors while accepting different operations. A test using the wrong one can fail after successful provider admission and misidentify that failure as a compiler or runtime problem.

## What happened

The 2026-10-05 [single-register aggregate record](https://github.com/eunomia-bpf/ebpfos/blob/f6877d3f/experiments/s-composed-perf/README.md#single-register-integer-aggregate-results-2026-10-05) records a driver querying runtime counters on an admission fd rather than the control fd. The driver was corrected. The final four-vCPU KVM diagnostics bound and exercised three aggregate-result providers, with 12,000 ordinary compiled comparisons, zero ordinary fallback and balanced lifecycle checks. Raw: `results/s-integer-aggregate-return-20261005.tar.gz`, including failed guests and the final commands/logs. The report identifies neither the exact failing ioctl return nor an isolated performance delta for this driver correction; neither is inferred here.

## Root cause

The driver confused the operation supported by a handle with its being a valid integer fd. Counter access belonged to the test control device, while the admission descriptor represented a different object.

## Options and trade-offs

Retrying or bypassing the query hides a broken observation. Using the existing correct control descriptor costs a small harness repair and preserves the original assertions. Distinguishing handle roles in local variable names and API boundaries can catch the mistake without adding a product admission policy. No extra verifier authority, Linux source change or runtime speedup follows. Today's compiled runtime has different interfaces, but [AGENTS.md](../../AGENTS.md) still requires actual execution evidence: failed observation must not become a passing result.

## Decision and rule location

The historical harness corrected the descriptor and retained the failures. The native admission/control route is retired under [Design](../design.md). This is a fixed diagnostic defect, not a rule to restore that API.

## Notice it early

Associate each ioctl with the object opened to support it, and report the failed observation separately from build, stock load, binding and execution. Check that the counters came from the control interface actually exercised by the guest.
