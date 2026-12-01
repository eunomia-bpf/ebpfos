# A rejected entry returned zero without recording its fault

An entry that refuses execution must not expose its unwind placeholder as a successful source result. Result values and failure status need separate handling, especially for nested calls and valid zero or void results.

## What happened

On 2026-10-05 [f57de733](https://github.com/eunomia-bpf/ebpfos/commit/f57de733) reproduced a zero-result/zero-fault bug. The [native runtime record](../history/runtime-before-end-state/README.md) describes mismatched context stubs: a stub from another program, or one called under the wrong export lease, returned an unwind placeholder without faulting the matching invocation. Kernel `5ed9fab6c` made typed exit report `-EPROTOTYPE`, preserved any earlier fault, and restored parent usability after child exit. An unrelated interrupted BPF run could not fault the interrupted lease. Four-vCPU KVM covered 300 rejection checks, 200 parent calls and 300 fresh calls. Raw: `results/s-entry-fault-propagation-20261005/fault-only/`. No composed BusyBox gain was claimed.

Later on 2026-10-05 [kernel 4bce8dbbb](https://github.com/eunomia-bpf/ebpfos-linux/commit/4bce8dbbba5c37543c062673c4881aa7a3d56a5a) fixed the same false-success pattern in the pointer-result service. After the separate [error-valued BTF-record crash](error-valued-map-btf-record.md) was repaired, a stock-admitted entry passing an unrelated valid scalar map published successfully but returned `expected=-71 error=0 actual=NULL`. The service now recorded EPROTO for a map different from the publication-selected channel, through the existing active-run-context first-fault recorder; typed exit released the unconsumed selected-channel reference. An earlier EIO remained EIO. Raw `results/s-result-channel-fault-20261005/{publication-only,after,evidence}/` and the [whole S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05) retain 1,000 calls for each of two wrong-channel providers, NULL/non-NULL results, both native reference counters and zero final active leases. Linux 7.1.8 #69 / LLVM 18.1.3 four-vCPU KVM loaded 42 positive fixtures and passed both 262,144-call parallel backends. No body was replayed, verifier rule changed or BusyBox running gain claimed.

## Root cause

Inference: early entry rejection bypassed the normal error-recording path, while the placeholder zero overlapped a legitimate source return. Nested scope identity determined which invocation owned the error.

The old service returned immediately on a channel mismatch without recording an error. Its NULL placeholder overlapped a valid source result, just as the earlier rejected entry's zero did. Inference from the source patch and publication-only failure: correctly refusing to consume a wrong map was insufficient when the caller received no failure status. [Kernel patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/4bce8dbbba5c37543c062673c4881aa7a3d56a5a).

## Options and trade-offs

Returning a sentinel alone is low effort and fails for valid zero/void or full-width results. Separate failure state preserves result semantics but requires precise nesting, first-fault preservation and cleanup. Replaying the native function after a partial effect risks duplicate work; a correct status channel does not prove rollback. A compiled runtime must solve the same generic error and rollback obligations under [Design Safety/P4](../../docs/design.md), without reviving the native lease API. No performance improvement follows merely from fixing status propagation.

Silently discarding a mismatched channel protects that map but loses the Linux call's success/failure distinction and can leave an owned result needing cleanup. Recording the invocation's first fault and releasing the unconsumed reference adds status/cleanup work while preserving valid NULL returns and ownership. Rejecting all extra maps would unnecessarily restrict state; replaying a failed effectful body risks duplicate effects. The stock verifier still checks the actual pointer stores and references, while runtime channel identity remains a separate contract. Today's compiled runtime must preserve those observations without reviving this native service. No performance improvement was established by this correctness change. [Whole S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Decision and rule location

The observed status bug was fixed in the transitional runtime, later retired under [Design Not part of the design](../../docs/design.md). Design Safety owns failure-before-commit rollback. General effectful-call recovery remains open.

The retired service required the exact selected map even for NULL results, recorded EPROTO on mismatch and preserved the prior fault while cleaning up. [Design Safety/P4 and Loading and linking](../../docs/design.md) owns faithful errors, ownership and compatible compiled bindings now. The observed status bug was corrected; that is not a proof of general rollback. [Kernel repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/4bce8dbbba5c37543c062673c4881aa7a3d56a5a).

## Notice it early

Test invalid entries whose valid source result can be zero or void. Observe result, first fault, active scopes and a fresh call after nested rejection; never infer successful execution from the placeholder alone.

Pass a valid same-sized unrelated map to the result operation, for both NULL and non-NULL results and with an earlier fault already recorded. Observe explicit status and both native reference counters through final exit, rather than treating NULL as successful completion. [Retained controls](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Related lessons

[Fault semantics](fault-semantics.md), [safe MSR fault status](msr-safe-fault-status.md), [execution context](../../docs/dev/lessons/execution-context.md).
