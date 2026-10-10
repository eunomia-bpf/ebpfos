# A native compiler crashed while building the workload environment

An internal compiler error during environment setup prevents the workload and its oracle from executing. It must remain a toolchain failure rather than an application or verifier verdict.

## What happened

The July 1 [environment/debug suite](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-terminal-bench-env-debug-suite-reproduction.md) records `incompatible-python-fasttext` failing before the agent/parser tests during Docker build. Installing `fasttext==0.9.3` under Python 3.13 reached a g++ internal compiler error in `src/args.cc`. Raw: `results/reproduction/2026-07-01-official-workloads/terminal-bench-env-debug-oracle-suite/tb-run.log` and its dated `run.log`. The row was retained as a build boundary with no parser verdict.

## Root cause

The native compiler did not complete extension compilation. The report supplies the failing source and compiler diagnostic but no isolated cause; blaming a source bug or general Python incompatibility would exceed that evidence.

## Options and trade-offs

Isolating the compiler invocation and using a supported toolchain/base environment may make the workload runnable, with extra effort and changed environment identity. Retaining the original setup failure preserves artifact fidelity. Substituting a prebuilt extension avoids this build but changes the experiment. None establishes stock BPF acceptance, current Linux-source execution or performance.

## Decision and rule location

The historical report kept the failure and proposed controlled setup before release use. [AGENTS.md Safety invariant](../../AGENTS.md) owns actual toolchain identities and raw failures; [design Measurement](../design.md) separates setup from executed source.

## Notice it early

Read the first compiler error and determine whether the workload or tests started. Preserve the compiler command/environment and label adapted rebuilds separately from the original attempt.
