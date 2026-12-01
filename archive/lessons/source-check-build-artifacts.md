# A source check required a generated library archive

A check for missing committed source must distinguish source inputs from generated build outputs. Requiring an archive before the build that produces it makes a clean checkout fail while a used checkout passes.

## What happened

On 2026-10-03 [172ec96f](https://github.com/eunomia-bpf/ebpfos/commit/172ec96f) records `check-drivers.sh` requiring the gitignored `kernel/tools/bpf/bpftool/libbpf/libbpf.a`: its reference scan included `.a` although its comment claimed to check committed sources and scripts. A clean pre-build checkout failed. The patch restricted that scan to the observed `.c`, `.h`, `.py` and `.sh` source/script references. The commit body and diff are the direct evidence; they identify no KVM run or results path for this host-check failure. The retired differential machinery is documented in [its STATUS](../history/toolchain-before-end-state/difftest/STATUS.md).

## Root cause

The check treated a generated dependency as an existing repository input. Its outcome depended on leftovers from an earlier build rather than whether the driver named available source.

## Options and trade-offs

Committing or copying the archive hides the dependency error, increases storage and risks stale code. Building first can establish that a library is producible, at build cost, but does not turn it into committed source. Checking source availability before building, then checking actual build success at the build stage, preserves useful diagnostics with small orchestration effort. This distinction changes neither Linux behavior nor stock-verifier acceptance and claims no runtime speedup. It fits today's C++/libbpf compiler and the shared-disk policy without requiring artifact provenance gates.

## Decision and rule location

The historical check stopped requiring `.a` files as source. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns useful checks for observed bugs and the shared checkout workflow; [Implementation](../../docs/implementation.md) owns actual build/admission progress. The source-check defect was fixed in its recorded scope; the old differential route is retired.

## Notice it early

Run source-only diagnostics before any build in an otherwise valid checkout. Classify a missing path by its producer: committed input, generated library, or runtime output. A successful old build directory must not be necessary to establish source availability.
