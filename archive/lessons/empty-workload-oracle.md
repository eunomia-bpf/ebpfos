# An unknown workload generated an empty passing comparison

A successful comparison of two empty logs establishes no workload behavior. A misspelled or renamed workload must be reported as unsupported rather than treated as a successful zero-operation experiment.

## What happened

On 2026-10-02 [005346f3](https://github.com/eunomia-bpf/ebpfos/commit/005346f3) recorded that `trace.c` warned about an unknown trace kind but returned zero. Its empty output could therefore compare equal on both replay arms and pass vacuously. The correction returned status 2 and made the host self-test derive the kind set from the generator's dispatch. The full archived [differential status](../history/toolchain-before-end-state/difftest/STATUS.md) preserves the defect and correction. The commit does not identify a raw failed-run experiments or a new KVM run for this repair; the separately listed successful guest experiments are not evidence that an unknown kind ran.

## Root cause

The generator's failure status contradicted its diagnostic. Inference: equality of outputs was allowed to stand in for evidence that the requested operations existed.

## Options and trade-offs

Rejecting an unknown kind is cheap and preserves the experiment's Linux workload meaning. Treating it as an intentional empty workload would need an explicit distinct request; otherwise it silently changes the claim. Checking an executed operation count can catch further vacuity at modest reporting cost, but does not establish that the compiled implementation was selected or that bytes and errors matched. Stock verifier acceptance and runtime performance require actual compiled programs and execution, independent of this orchestration repair.

## Decision and rule location

The old generator failed unknown kinds. Today's [Measurement and Verification](../../docs/design.md) and [execution-evidence rule](../../CONTRIBUTING.md) require real observations for the claimed workload. This records an observed false-pass mechanism, not a reason to revive the retired manifest gates or native routes.

## Notice it early

Try one deliberately unknown workload name and inspect its exit status and trace. For a nonempty experiment, confirm that the requested operations actually appear before interpreting equality as a result.
