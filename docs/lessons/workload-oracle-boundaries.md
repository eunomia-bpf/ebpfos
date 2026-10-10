# An adapter or fixture failure was not an application result

A differential runner can fail because of packaging, permissions, parsing or the oracle itself. Agreement of two incomplete or wrong streams is not proof of correct Linux behavior.

## What happened

In the 2026-07-29 log, [233688d1](https://github.com/eunomia-bpf/ebpfos/commit/233688d1) repairs the Spindle workload oracle, [6fae06d0](https://github.com/eunomia-bpf/ebpfos/commit/6fae06d0) repairs the source-task pytest adapter, and [3e4e35ba](https://github.com/eunomia-bpf/ebpfos/commit/3e4e35ba) accounts for readdir buffer retries. [The phase record](../history/2026-06-to-09-phases.md) limits reviewed workflow claims. The later [differential README](../history/toolchain-before-end-state/difftest/README.md) compares complete byte streams; [M2 history](../history/2026-10-10-m2-busybox-set-rounds.md) records controls rejecting identical but incorrect states and a BusyBox executable-mode loss before source execution.

On 2026-10-10, sequential scalar-test seeds held the second argument at zero
when the first argument's range exceeded the number of cases. A wider small-
value sample exercised all decoder rows but still produced only zero returns.
An optional seed stride now scatters samples across both input axes; the default
corpus is unchanged. `HUF_selectDecoder` then matched 4,096 separate KVM pairs
covering all 16 table rows, 256 scale values and both returns (281 ones).
The earlier restricted samples and a 128-case default-input comparison remain
in `results/v-type-next-20261010.tar.gz`. Case count alone did not show coverage.

## Root cause

Inference: setup success, parseable output or mutual equality was sometimes insufficient to establish the intended oracle’s behavior. The cited repairs are distinct failures, not one assumed root cause.

## Options and trade-offs

Comparing returns alone is cheap but misses partial writes and stream loss. Independent expected-state checks and complete ordered output cost fixture effort and catch observed oracle bugs. Native Linux run separately supplies the semantic baseline, while exact input and error scope preserve P4. Tests remain bounded evidence and cannot prove all source paths; timing belongs to a separate measurement.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require real KVM and a separate native differential oracle.

## Notice it early

Check that each side executed the intended body and all observations are present. Include controls where both streams share the same error.

## Related lessons

[guest output attribution](guest-output-attribution.md), [source less admissions](source-less-admissions.md), [performance attribution](performance-attribution.md).
