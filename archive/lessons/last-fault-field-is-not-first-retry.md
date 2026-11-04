# The last fault record did not identify the first retry callback

A scalar read's retry can lead to one replacement fault, but a bulk copy can
fault on several pages after it resumes. A fixture inherited a check that
the replacement object's last fault carried TRIED. That field did not
identify the callback the check meant to inspect, so a successful native
copy was stopped by a fixture assertion. [Original and corrected attempts](../../experiments/proto/archive/process-versions/mapping-retry-copy/analysis.md).

## What happened

On 2026-10-10, [12a66eef](https://github.com/eunomia-bpf/ebpfos/commit/12a66eef)
published two native KVM attempts and their extracts. Attempt a stopped at
`cold-retry-calls-new-method`, which required the replacement's last flags
to contain TRIED and exclude USER/VMA_LOCK. It exited one with no completed
case or module summary. Its raw prints neither fault count nor flags, so
which conjunct failed is unknown. Reported errno 9 was stale from an earlier
deliberate EBADF check, not a copy error.

Attempt b removed that last-fault requirement while retaining the callback
time check. All 32 cases completed. Cold replacements receive two resumed
callbacks on different pages; their last flags are 2580 without TRIED. Warm
replacements receive three prefault callbacks and no additional callback
during resumption; their last flags remain 2644 with unchanged timestamps.
The extract does not record every callback's flags/order or the first
replacement's TRIED flag. This establishes the last-field assumption's
failure without inventing attempt a's state.

The [analysis](../../experiments/proto/archive/process-versions/mapping-retry-copy/analysis.md) cites
`results/px1-mapping-retry-copy-20261010a/` and
`results/px1-mapping-retry-copy-20261010b/`, a one-row failed-attempt CSV and
32-row measurements CSV. Native Linux #63, GCC 13.3.0/ld 2.42 and QEMU 8.2.2
ran with four vCPUs; no BPF load or compiled component ran.

## Root cause

One overwritable summary field was treated as a record of a particular
earlier event. The new operation can perform more faults than the old scalar
fixture, so the field's observation scope changed. The original failed
attempt does not prove a native semantic failure or an exact flag value;
the completed control independently demonstrates why last is not first.
[Fixture correction and retained limits](../../experiments/proto/archive/process-versions/mapping-retry-copy/analysis.md).

## Options and trade-offs

Keeping the scalar fixture's assertion is cheap but rejects an allowed
multi-fault copy. Removing the unsupported last-flag condition while retaining
time, byte and ownership observations was the small chosen repair; it leaves
first-fault flags unknown and supplies bounded native evidence for
[Design P4/Measurement](../../docs/design.md). Recording every callback or a specifically
identified first retry would add instrumentation/storage and could perturb
timings, but answer that narrower flag question. It is proposed, not executed
in this publication. No option changes stock rules or Linux copy behavior;
fixture waits and instrumentation supply no runtime-speed comparison.

## Decision and rule location

The corrected client drops only the invalid last-fault condition. The
published [analysis and extracts](../../experiments/proto/archive/process-versions/mapping-retry-copy/analysis.md)
retain both attempts; [AGENTS.md Execution evidence](../../AGENTS.md) owns
honest unknowns and native-versus-BPF scope. No product rule follows.

## Notice it early

When extending one access to a copy or traversal, count possible events
before reusing a summary field. Identify which event each assertion observes.
Retain failed-attempt output and separate stale errno, fixture failure and
native return; do not fill missing flags from the successful rerun.

## Related lessons

- [Native copy across mapping replacement](px1-mapping-retry-copy.md).
- [Retry file pins and replacement lookup](px1-mapping-retry-rebind.md).
- [Fault status versus store effects](fault-status-store-effects.md).
- [Protocol oracle phase state](protocol-oracle-phase-state.md).
