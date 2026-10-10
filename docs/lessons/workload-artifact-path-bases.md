# Relative artifact paths changed meaning inside workload children

A repository-relative artifact path ceases to identify the intended file when a child changes directory or an application resolves it under its own prefix.

## What happened

On 2026-07-28 [46f471db](https://github.com/eunomia-bpf/ebpfos/commit/46f471db) fixed nginx interpreting its relative configuration under `-p`. [5a2308d7](https://github.com/eunomia-bpf/ebpfos/commit/5a2308d7) fixed Bazel’s `execl` after workspace `chdir`; [eee4d5d9](https://github.com/eunomia-bpf/ebpfos/commit/eee4d5d9), 2026-07-29, records the recurrence. [e336f4f9](https://github.com/eunomia-bpf/ebpfos/commit/e336f4f9) fixed a Spindle manifest read after directory change. Each failed before its focal workload result; the commits contain dated raw-result paths.

## Root cause

Paths were constructed in one directory context and consumed in another; aggregate EIO or empty application logs obscured the failed launch.

## Options and trade-offs

Canonicalizing executable/configuration/manifest paths before changing the base costs little and preserves the workload. Copying artifacts into every workspace adds disk use and can change inputs. The repair changes no Linux or stock verifier semantics and fits P4’s exact source oracle.

## Decision and rule location

Historical runners use absolute paths at these boundaries. [AGENTS.md](../../AGENTS.md) owns honest execution claims; no new identity gate is needed.

## Notice it early

Exercise the child’s actual working directory and prefix, and preserve its exec failure before waiting for application-ready markers.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [test snapshot runtime fixtures](test-snapshot-runtime-fixtures.md).
