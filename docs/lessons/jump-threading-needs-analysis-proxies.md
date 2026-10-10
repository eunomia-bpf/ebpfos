# Standalone jump threading needs analysis-manager proxies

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

Inference: jump threading's alias-analysis dependency reaches a module
analysis through the function manager's proxy. A standalone function-pass
harness needs the same manager wiring that `opt` supplies; successful pass
registration alone does not establish that dependency.
