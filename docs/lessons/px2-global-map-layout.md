# Separate globals did not form the assumed userspace structure

A set of separately declared globals does not promise a userspace aggregate layout. Matching the total data-map size can leave every field access wrong.

## What happened

On 2026-10-10 [ed0c0215](https://github.com/eunomia-bpf/ebpfos/commit/ed0c0215) retained the live-value control’s first stock KVM setup: ten entries loaded, then the first result check failed. The harness assumed values/touched/result order; emitted ELF placed touched at 0, values at 8 and result at 136 in the same 144-byte map. Raw failure: `results/proto-call-live-values-20261010/`. A [shared C structure](../../experiments/proto/call-live-values/shared.h) corrected fixture/harness layout; all 1,010 final sums passed in `results/proto-call-live-values-shared-20261010/`. See [the report](../../experiments/proto/call-live-values/README.md). This was no compiler/verifier rejection or completed initial timing run.

## Root cause

The harness substituted declaration order for the emitted section layout. Equal size established extent, not offsets.

## Options and trade-offs

Reading actual ELF/BTF symbol offsets preserves independent source globals with metadata effort. A shared declared structure is simpler for this synthetic fixture and makes its ABI explicit, but regrouping arbitrary kernel globals would need a semantics argument. Guessing offsets is wrong. Both faithful choices leave stock verification unchanged and support P4; setup success adds no performance credit.

## Decision and rule location

The prototype uses a shared header. [Design Compilation](../design.md) owns actual source layouts and [AGENTS.md](../../AGENTS.md) owns honest failed setup.

## Notice it early

Inspect symbol offsets as well as map size; test one known value in each field before collecting timing.

## Related lessons

[btf storage extent](btf-storage-extent.md), [workload oracle boundaries](workload-oracle-boundaries.md), [configured btf layout cohort](configured-btf-layout-cohort.md).
