# Compiler fixtures lagged the committed call contract

A compiler test can fail before exercising its intended pointer rule when its positional call arguments or metadata dictionary lag behind the committed tool interface. Such a failure is a fixture defect, not evidence that the generated Linux operation failed compilation or stock verification. [September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4).

## What happened

On 2026-09-20 [38c55d97](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4) reported that both per-CPU and runtime-object-root fixtures still passed 24 positional arguments to `pack_program`, omitting the new `nonnull_select_pointer_calls` slot. Their provenance dictionaries also omitted `typed_aggregate_copies` and `typed_aggregate_call_outputs`, which the committed tool indexed directly. The body records `TypeError`/`KeyError` and says both suites passed after adding the argument and keys. These are attributed host-test results; the commit names no raw directory or new KVM execution. The whole patch changes only the two test files.

## Root cause

The fixtures encoded an older invocation/schema independently of the committed tool. Positional assembly of a long argument list made a newly inserted field easy to miss, while handwritten metadata did not reflect the required records. This is distinct from [an incomplete isolated snapshot](test-snapshot-runtime-fixtures.md): the selected tool existed, but the caller supplied the wrong interface. [Reported failures and source diff](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4).

## Options and trade-offs

Updating actual test callers with an interface change costs small coordination effort and preserves the intended diagnostic. Named arguments or a shared fixture builder can reduce positional drift, but an overly helpful default can conceal a missing record the production compiler must handle explicitly. Silently changing the compiler to accept the stale fixture is easy and can weaken the tested input contract; blaming a host exception on the verifier invents a rejection. Today's C++ LLVM passes should expose clear interfaces, with Python confined to orchestration and tests. This repair changes neither source Linux behavior, stock admission nor measured runtime performance. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4); [design Compilation/P2](../design.md).

## Decision and rule location

The historical fixtures gained the missing argument and typed keys; their reported host suites passed. [AGENTS.md](../../AGENTS.md) owns honest stage/failure reporting and preservation of other lanes' work; [design Compilation and Measurement](../design.md) separate host compiler diagnostics from real stock/KVM outcomes. This adds no fixture-schema admission gate to the product.

## Notice it early

Run the affected test entrypoint against the committed interface and locate whether the exception occurs before the intended transformation. Review every caller of a changed signature and required metadata fields together. Retain the first host failure rather than rerunning KVM to diagnose a `TypeError` or `KeyError`. [September fixture record](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4).
