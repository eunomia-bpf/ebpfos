# The guest PATH selected a wrapper instead of the tested executable

A command name can resolve to a different implementation inside the guest. A host check of that name does not establish which executable the guest will run.

## What happened

The [2026-07-28 FxMark preflight](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-fxmark-fast-path-preflight-v1-failure.md) failed at its first BPF inventory: the host selected /usr/local/sbin/bpftool, but the guest selected a distribution /usr/sbin wrapper that required an absent 7.1.0-rc7 package. It produced an empty inventory after the affinity barrier. The repair passed an explicit copied runtime binary. Raw `results/experiments/fxmark-fast-path-preflight/20260728T-fxmark-fast-path-preflight-v1/`; no patched condition or mechanism result was obtained.

## Root cause

The runner depended on environment-specific command resolution instead of the actual executable available in its deployment.

## Options and trade-offs

Relying on PATH is convenient but may choose wrappers or incompatible installations. Passing the intended executable costs small packaging effort; its real dependencies still need to exist. Inventing an empty inventory masks failure. This is setup, independent of Linux behavior, stock verifier admission and runtime speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual tested scope. The old path-view implementation was retired; this is historical evidence rather than present compiler completion.

## Notice it early

Inspect the executable actually invoked inside the guest and its first stderr. Test launch with the guest environment, rather than only the host shell.
