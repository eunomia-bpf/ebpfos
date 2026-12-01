# Fault recovery does not supply a result value by itself

The recorded failure or scope limit shows why fault recovery does not supply a result value by itself.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

The native faulting-load prototype exercised actual vmalloc guard-page faults
in KVM: 56 cases, zero mismatches. Type-3 recovery skipped the status-clear
instruction and retained the pre-load destination, including a nonzero
sentinel. Zero on failure came from explicit initialization, not a universal
exception-handler rule. Seven type-20 loads crossing into the unmapped page
instead reconstructed 1–7 readable bytes; a wholly unmapped first word was
not tested because it violates that handler's precondition.

The existing exception-table-type lesson still applies. A value/status
contract must describe register initialization, continuation and entry type;
recovery does not create read authority. Rules remain in `docs/design.md` P4
and the assembly/exception compilation architecture.
Evidence: `archive/experiments/proto/archive/native-abi/faulting-load/README.md`, compressed raw output
in `results/px3-faulting-load-20261010-01/`.

## Root cause

The native fixup skipped an instruction and preserved the destination’s earlier value; explicit initialization produced zero.

## Options and trade-offs

Treating every fault as zero is cheap and changes Linux behavior. Modeling register initialization, handler type and exact continuation costs lifting effort and preserves native recovery. Stock read authority remains a separate obligation. P1/P4 needs these source facts; fifty-six native cases do not establish every fault or a BPF closure.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Use a nonzero pre-load sentinel and a truly unmapped page; honor first-word readability preconditions.

## Related lessons

[exception table types](exception-table-types.md), [fault semantics](fault-semantics.md).
