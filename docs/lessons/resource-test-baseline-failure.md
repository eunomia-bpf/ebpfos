# A resource-control test failed its own unrestricted baseline

A resource-control experiment cannot attribute a failure to its proposed restriction when the baseline already fails to execute the intended payload. A nominal memory allowance is not automatically enough for an interpreter and its allocations.

## What happened

The [July 1 Sandlock reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-branchfs-sandlock-workload-reproduction.md) records 354 passing Python tests and two resource-control failures. In `test_restrict_max_memory`, the unrestricted 256 MiB baseline did not complete a 128 MiB Python allocation on this host. `test_throttle_result_correct` separately returned failure. Raw: `results/reproduction/2026-07-01-official-workloads/sandlock/sandlock-python-pytest.log`. The report kept both negative and did not claim full resource-control conformance.

## Root cause

The baseline precondition failed. Interpreter/runtime overhead or host constraints are possible explanations, inferred rather than diagnosed by the report; the CPU-throttle failure’s cause also remained unassigned.

## Options and trade-offs

Measuring an adequate baseline budget first costs diagnostic effort and preserves the intended comparison. Reducing the payload changes stress; increasing only one side’s budget creates a mismatched test. Retaining an unresolved result is honest and costs no product changes. The historical resource test is outside today’s compiler admission; verifier budgets must remain unchanged, and baseline failure supplies no speed or Linux-equivalence claim.

## Decision and rule location

The reproduction withheld resource-control conformance while keeping independently passed tests. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own matched subjects and bounded claims.

## Notice it early

Confirm the baseline completes the same payload before comparing restrictions. Report total process resource use and named failure stage rather than assuming payload bytes equal required memory.
