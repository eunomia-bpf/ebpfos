# Clang and llc used different stack-metadata option spellings

A compiler investigation can fail in command-line setup before it observes any frame or verifier behavior. Frontend and backend tools may expose the same metadata feature under different option spellings.

## What happened

On 2026-10-10 [145c193a](https://github.com/eunomia-bpf/ebpfos/commit/145c193a) retains the initial failed metadata-option attempt in `results/proto-call-chain-stack-20261010/`. [The report](../experiments/proto/archive/performance/call-chain-stack/README.md) records Clang’s `-fstack-size-section` and llc’s `-stack-size-section`, with corrected frame metadata and stock load controls in `results/proto-call-chain-stack-tail-control-20261010/`.

The spelling failure is a host tool invocation failure, not a BPF compiler semantic rejection, verifier verdict or execution. This workstream did not rerun it.

The assembly frame probe on 2026-10-10 similarly passed `strip-debug` as an LLVM 18 pipeline pass name. `opt-18 -passes=strip-debug` failed before analyzing source IR; `opt-18 --strip-debug` succeeded as a command-line option. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-frame-context-20261010.tar.gz` (`invalid-pass.log`, `commands.json`, `source-scope.bc`). This setup error contributes no compiler or verifier rejection.

## Root cause

The diagnostic applied the wrong interface spelling for the selected compiler tool.

## Options and trade-offs

Guessing a shared spelling saves a lookup but can leave the requested measurement unexecuted. Checking the actual configured frontend/backend interface and retaining the failed command costs little and avoids repeating expensive guests. Emitting diagnostic metadata changes no Linux behavior or stock limits; its successful generation supplies sizes rather than a runtime performance result. P9 measurement still depends on actual emitted artifacts and admitted real closures.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) owns real compiler identities and raw failures; the diagnostic runner owns its tool-specific options. This adds no product gate or rule.

## Notice it early

Confirm which tool consumes an option and check its exit/error before interpreting absent metadata as a source/compiler limitation.

## Related lessons

[px2 stack diagnostic boundary](px2-stack-diagnostic-boundary.md), [px2 private stack call chains](px2-private-stack-call-chains.md), [msr safe helper name](msr-safe-helper-name.md).
