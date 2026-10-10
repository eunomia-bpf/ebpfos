# Small loops can exhaust stock verifier proof work

Static BPF instruction count is a poor estimate of verifier proof cost. Input-controlled loops can generate enough path and state exploration to exhaust the unchanged verifier budget even when the emitted body is very small.

## What happened

On 2026-10-10 [8fb4b341](https://github.com/eunomia-bpf/ebpfos/commit/8fb4b341) tested eight fixtures with LLVM 18.1.3/BPF v3 against canonical stock `2d3e88d9f` in KVM. Unconstrained-count, recurrence and sentinel walks (12, 10 and 15 instructions) rejected at 1,000,001 processed instructions. Fixed/clamped counts, right-shifts and bounded retries loaded. Shape fixtures were load-only; accepted cases had named global success, and rejected log tails omitted the named start messages. [The report](../../experiments/proto/loop-shapes/README.md) and `results/proto-loop-shapes-20261010/` retain the logs and state statistics.

A separate executed recurrence used resumable steps; its context and timing limits belong to [the execution-context lesson](execution-context.md). This lane reran neither control and gives no source-function admission credit.

## Root cause

Input-dependent state evolution made verification expensive; bounding fixture iterations reduced explored work. This does not show that every source loop has a finite source-visible bound.

## Options and trade-offs

Small bodies reduce code size but need not reduce verifier paths. Source-proven bounds preserve Linux semantics and can reduce proof effort; imposing an arbitrary cap changes operations. Faithful resumable lowering requires continuation state and context, costs runtime/compiler work, and must pass stock checks for each step. Raising budgets or hiding structure violates the invariant. P3/P4/P9 require distinct proof-cost and execution measurements.

## Decision and rule location

[Design Execution and P3/P4](../design.md) own bounded resumable steps; [AGENTS.md](../../AGENTS.md) keeps verifier semantics and budgets unchanged. The fixtures diagnose shapes, not newly admitted Linux bodies.

## Notice it early

Inspect processed instructions, total states and actual terminal diagnostics, rather than judging verification cost from static instruction count.

## Related lessons

[loop scalar range](loop-scalar-range.md), [loop caps short io](loop-caps-short-io.md), [execution context](execution-context.md).
