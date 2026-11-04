# Standalone jump threading needs analysis-manager proxies

A standalone LLVM pass harness can register a function pass without wiring
the analysis managers its dependencies need. Repairing that harness crash
also does not establish that the proposed optimization fixes the source
compilation problem.

## What happened

On 2026-10-10 an LLVM 18.1.3 assembly-frame diagnostic registered only
function analyses before running `JumpThreadingPass`. It crashed in
`AnalysisManager<Function>::getResultImpl` through `AAManager::run`; the
retained signal backtrace names that path. Registering module, CGSCC,
function and loop analyses and calling `PassBuilder::crossRegisterProxies`
removed the crash. The repaired trial still failed the original frame bound;
jump threading and its analysis copy are not part of the published rule.

[Analysis and CSV](../../experiments/p-asm-files/BATCH.md) cite
`results/p-sparse-frame-20261010.tar.gz`: `thread-trace.log`,
`missing-proxy-ranges.h`, `sparse-thread-proxy-ranges.h`, `proxy-probe.log`
and `proxy-probe.json`. The first trial exited 139; the repaired trial
exited zero and reported no lifting gain. A debugger attempt also failed
because `gdb` was absent; the C++ signal handler supplied the stack trace.

The [published evidence commit](https://github.com/eunomia-bpf/ebpfos/commit/f6fcd666dbeec274ec9b8f0c73da9e946198a5a8)
retains both diagnostic outcomes and the separate correlated-frame rule.
Neither jump-threading attempt produces a stock load or guest execution.

## Root cause

Inference: jump threading's alias-analysis dependency reaches a module
analysis through the function manager's proxy. A standalone function-pass
harness needs the same manager wiring that `opt` supplies; successful pass
registration alone does not establish that dependency.

## Options and trade-offs

These alternatives are inferred from the two trials. Wiring the standard
manager/proxy set adds small harness effort and preserves the pass's expected
analysis environment. Omitting alias analysis or suppressing the crash would
not establish a valid optimization result. Using `opt` provides its existing
wiring but still needs the actual lifted input and outcome check. Adding jump
threading to the product after a clean harness exit would add compiler work
without a measured lifting gain; the trial was withheld. The published
source-derived phase correlation instead addresses the frame relation, with
its own negative controls and remaining stack refusals. No option changes
stock semantics or budgets, and no runtime performance is measured.
[Design P2/P3/P4/P9](../../docs/design.md) requires a generic faithful compiler repair
with real outcomes, rather than treating a host exit as admission.

## Decision and rule location

The complete standard analysis wiring remains in the archived diagnostic
overlay; jump threading is absent from the published frame rule. The
[private-frame implementation](../../tools/componentizer/plan/asm_private_frames.h)
and [producer report](../../experiments/p-asm-files/BATCH.md) retain that
distinction. This is a compiler-harness fact, not a new verifier gate.

## Notice it early

When a standalone pass crashes in an analysis lookup, inspect its dependent
manager/proxy wiring before changing the source transformation. Save the
backtrace and re-check the original compilation barrier after repair. Keep
missing-debugger diagnostics and a clean but zero-gain trial distinct from
the successful later rule. [Recorded outcomes](../../experiments/p-asm-files/correlated-frames-20261010.csv).

## Related lessons

[Caller/phase frame bounds](assembly-frame-bounds-need-path-and-phi-correlations.md),
[loop scalar bounds](loop-scalar-range.md),
[zero-gain probes](zero-gain-probes.md).
