# Safe MSR recovery preserves both value and error status

Safe RDMSR lifting must reproduce the data result and error status selected by Linux’s exception handler; a generic zero-on-fault rule loses the distinction from other handlers.

## What happened

On 2026-10-10 the prototype workstream recorded the following evidence. This lessons workstream did not rerun it.

A native KVM test compared the safe RDMSR instruction/exception sequence with
Linux's helper on four CPUs. All eight comparisons matched: GS_BASE succeeded;
invalid index `0xffffffff` returned zero and `-EIO`. Single-batch valid reads
cost 55.66–64.99 ns, while invalid reads/recovery cost 33.17–77.66 microseconds
in this VM. This is not a bare-metal cost or BPF admission result.

The explicit error is part of source semantics, and this handler differs from
type-3 MOV register retention. Existing exception semantics remain
in `docs/design.md` P4 and the assembly architecture.
Evidence: `archive/experiments/proto/archive/native-abi/msr-fault-status/README.md`, compressed raw output
in `results/px3-msr-fault-status-20261010-02/`; build failure in `-01/`.

## Root cause

The recorded native helper comparison matched both result and status for the tested indices on four CPUs. It also measured substantial invalid-access recovery cost in this VM; that timing is specific to the test environment.

## Options and trade-offs

A generic fault-zero rule is simple but discards the error output and conflates exception types. Decoding the actual exception handler costs compiler work and preserves Linux semantics. The native comparison is an oracle for those inputs, not stock BPF admission. A compiled machine-operation route must still carry the same error contract; performance needs separate native and BPF measurements.

## Decision and rule location

[Design P4](../../docs/design.md) and [the exception-table lesson](exception-table-types.md) own instruction and exception semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence.

## Notice it early

Compare all outputs, including error registers, against the configured Linux helper on valid and invalid operations.

## Related lessons

[exception table types](exception-table-types.md), [fault semantics](fault-semantics.md), [msr safe helper name](msr-safe-helper-name.md).
