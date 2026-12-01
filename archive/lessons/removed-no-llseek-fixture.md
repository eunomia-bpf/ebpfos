# An unused no_llseek initializer blocked a native control build

A native fixture must compile against the actual diagnostic kernel API.
An unused file-operation initializer can refer to a removed symbol and stop
an experiment before any guest starts.

## What happened

On 2026-10-10, [efc6267c](https://github.com/eunomia-bpf/ebpfos/commit/efc6267c64eb823d73f82edcf1e246010a70eae0)
retained the `no_llseek` undeclared failure under
`results/px1-deferred-release-work-20261010a/`. Removing the unused `.llseek`
initializer allowed the next native KVM run's 64 cases. Seeking was never
exercised. [Analysis and CSV](../../experiments/proto/archive/runtime/deferred-release-work/analysis.md)
keep the failed build separate from `...20261010b/` execution.

## Root cause

This kernel lacks that older file-operation symbol. The failure is fixture
API compatibility, not release behavior, compiler lowering or verification.

## Options and trade-offs

Removing an unused initializer is a small fixture fix and leaves tested
release/work behavior unchanged. A local substitute or kernel change adds
unrelated code and requires a seek contract; another kernel changes the
baseline. The repair adds no stock rule, runtime speed claim or product C
implementation, consistent with [design native oracle](../../docs/design.md).

## Decision and rule location

The native fixture uses the current file-operation API.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope: the failed host build remains
diagnostic, never a KVM result. [Actual source and repair](https://github.com/eunomia-bpf/ebpfos/commit/efc6267c).

## Notice it early

Build against the selected kernel before launching the guest. Retain unsupported
API diagnostics and omit unused operations rather than inventing behavior
outside the experiment's question.

## Related lessons

[Release-created work](px1-deferred-release-work.md),
[module/toolchain compatibility](prototype-module-toolchain.md).

## Later XADD fixture

The [four-CPU XADD prototype](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/analysis.md)
hit the same missing symbol with frozen `b809cfaaf37b` headers. Its first
host build, `results/px3-xadd-memory-ticket-races-20261010-01/`, stopped at
that initializer and never reached KVM. Removing the unused callback let
`...20261010-02/` export the subsequent native ticket observations. Seeking
was not exercised. The [adjacent CSV](../../experiments/proto/archive/native-abi/xadd-memory-ticket-races/measurements.csv)
retains the original diagnostic and failed make command; compressed raw
retains original source and the actual header archive. This repeats the
fixture API fact and adds no compiler/verifier rule or seek execution claim.
