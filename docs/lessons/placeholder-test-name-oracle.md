# A benchmark oracle contained an unnamed test placeholder

An expected-test list containing a placeholder cannot reliably name the behavior it intends to check. A mismatch needs both data-quality and real test-failure analysis.

## What happened

The July 2 [full sample report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rebench-v2-hf-full-sample-attempt.md) classified `alibaba__fescar-382` as the sole evaluator mismatch: 24/25 expected fail-to-pass markers matched; the missing marker was `---NO TEST NAME FOUND YET---`. Its raw Maven run also failed in `TmRpcClientTest`. Raw: `results/reproduction/2026-07-02-official-workloads/swe-rebench-v2-hf-java-remaining/`, with selected spec, evaluator report and container log. The report did not credit that row as a clean reproduction.

## Root cause

The released oracle retained an unnamed marker. The report establishes that data defect and an actual Maven failure; it does not establish that replacing the marker alone would make the workload correct.

## Options and trade-offs

Keeping the row negative preserves the released artifact. Recovering the real test identity from source and recording an explicit correction improves the oracle but requires effort and a new run. Simply deleting the missing marker would weaken the expected set without evidence. This is benchmark repair, not Linux source translation or verifier repair, and supplies no performance result.

## Decision and rule location

The row remained mismatched and was not selected as a first-choice workload oracle. [AGENTS.md Execution evidence](../../AGENTS.md) owns accurate limitations; [design Measurement](../design.md) owns meaningful source assertions.

## Notice it early

Inspect expected-test names for placeholders before relying on aggregate matches. Check the corresponding raw failing test; a data defect does not erase an executed failure.
