# Relative artifact paths changed meaning inside workload children

A repository-relative artifact path ceases to identify the intended file when a child changes directory or an application resolves it under its own prefix.

## What happened

On 2026-07-28 [46f471db](https://github.com/eunomia-bpf/ebpfos/commit/46f471db) fixed nginx interpreting its relative configuration under `-p`. [5a2308d7](https://github.com/eunomia-bpf/ebpfos/commit/5a2308d7) fixed Bazel’s `execl` after workspace `chdir`; [eee4d5d9](https://github.com/eunomia-bpf/ebpfos/commit/eee4d5d9), 2026-07-29, records the recurrence. [e336f4f9](https://github.com/eunomia-bpf/ebpfos/commit/e336f4f9) fixed a Spindle manifest read after directory change. Each failed before its focal workload result; the commits contain dated raw-result paths.

The earlier [July 26 Bazel preflight implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-build-action-sandboxing-preflight-implementation.md) retains v2 reaching both actions and all expected policy decisions before the generated command lost its relative output path after changing directory. Capturing the absolute execroot output path beforehand repaired the runner; `results/experiments/build-action-sandboxing/20260726T-build-action-sandboxing-preflight-v3/` passed distinct outputs and concurrent isolation. The previous v1 external-rules download failure was a separate offline setup problem.

## Root cause

Paths were constructed in one directory context and consumed in another; aggregate EIO or empty application logs obscured the failed launch.

## Options and trade-offs

Canonicalizing executable/configuration/manifest paths before changing the base costs little and preserves the workload. Copying artifacts into every workspace adds disk use and can change inputs. The repair changes no Linux or stock verifier semantics and fits P4’s exact source oracle.

## Decision and rule location

Historical runners use absolute paths at these boundaries. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution claims; no new identity gate is needed.

## Notice it early

Exercise the child’s actual working directory and prefix, and preserve its exec failure before waiting for application-ready markers.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [test snapshot runtime fixtures](test-snapshot-runtime-fixtures.md).


The [October18 open-image phase report](../../experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/frontier-phases.md) recurred at report formatting: a repository-relative raw path reached `relative_to` unchanged after the saved receipts had been parsed. Normalize the input in `render`;24 host reporting controls pass, and the same published first stops partition into9,772 compiler and6,637 compiled-load failures. The retained initial exception is a reporting failure,not a compiler or KVM result.
