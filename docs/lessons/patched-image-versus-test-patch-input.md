# The released image and test patch assumed different source states

A test script that applies a patch requires a compatible initial tree. A released image may already contain changed code or a file the script tries to create; even a passing patched image does not establish before/after behavior.

## What happened

The July 1 [polyglot evaluation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-menvdata-polyglot-eval-extension.md) records two passing official MEnvData rows that tested already patched image states. The Rust `eyre-rs__color-eyre-114` image pulled but failed before tests because `tests/install.rs` already existed when the official new-file test patch was applied. The author explicitly declined deleting the file and withheld fail-to-pass credit. Raw: `results/reproduction/2026-07-01-official-workloads/menvdata-rust-color-eyre-114/run-summary.json`; passing Python/Go roots are named in the same report.

## Root cause

The patch’s new-file precondition conflicted with the image working tree. This is directly observed; the report does not diagnose how the image acquired that state.

## Options and trade-offs

Running the official script preserves source-artifact behavior but can remain negative. Resetting to the declared base and applying patches may support a before/after control, at build/environment effort and only after it actually runs. Deleting conflicts ad hoc makes an adapted fixture and cannot earn unmodified reproduction credit. These choices concern workload inputs; they do not change the stock verifier or establish current Linux compiler equivalence or speed.

## Decision and rule location

The report retained the Rust failure and labeled the Python/Go runs as patched-state evaluations. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own the current oracle scope.

## Notice it early

Inspect the actual tree and patch preconditions before evaluation. Report patch application, tests reached and before/after controls separately; a zero exit on an already fixed tree is not evidence that a regression was fixed.
