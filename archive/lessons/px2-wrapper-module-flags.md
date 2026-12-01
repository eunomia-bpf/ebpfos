# Kernel IR wrappers need matching LLVM module flags

The [proof-first NULL controls/CSVs](../../experiments/v-verifier/NULL-CHECK-COST-20261015.md)
recur at the same two-byte `wchar_size` boundary. The generic compiler control
uses `-fshort-wchar` before linking the saved Linux input; no module flag is
deleted. Its final11 controls are host checks, not entry execution. The
observed initial refusal and corrected commands are recorded under
`results/v-null-check-cost-20261015/`.

The recorded failure or scope limit shows why kernel IR wrappers need matching LLVM module flags.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

A BPF wrapper compiled with ordinary Clang flags would not link to canonical
kernel IR: `wchar_size` conflicted. `-fshort-wchar` matches that kernel build.
Raw: `results/proto-code-quality-20261010/failed-wchar-link.gz` and `link.gz`.
Trade-off: matching the source build's ABI flags keeps the diagnostic wrapper
compatible; deleting conflicting module flags would conceal the mismatch.

## Root cause

The diagnostic wrapper module declared a different wchar ABI from the canonical kernel IR.

## Options and trade-offs

Matching the source build flags preserves linkage with small setup effort. Deleting module flags is easy but conceals an ABI disagreement; rebuilding source with different flags starts a different baseline. The repair changes no stock rules and provides no runtime speed result; it supports P4.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Compare module flags and calling conventions before linking wrapper IR.

The [original division control/CSV](../archive/experiments/u-imports/private-loop-progress-20261013.md)
repeats this trap on 2026-10-13: its ordinary BPF diagnostic wrapper first
fails the `wchar_size` link. Matching `-fshort-wchar` repairs it; the compressed
failure remains `results/u-private-loop-progress-20261013/diff-link-wchar-failure.log.gz`.
The kernel module flags are retained. Separate-native execution then matches
2,050 results; the wrapper flag itself establishes no compiler admission gain.

## Related lessons

[bpf call abi](bpf-call-abi.md), [debug type recovery](debug-type-recovery.md).


## Native PIC flags also belong to source emission, 2026-10-11

The [unsigned pair control/CSV](../archive/experiments/u-imports/scalar-pair-progress-20261011.md)
records a host fixture emitted without PIC. Passing `-fPIC` while compiling
that existing LLVM IR still fails with `R_X86_64_PC32` against `observation`;
source emission with `-fPIC` fixes the same fixture. Raw:
`results/u-pair-progress-20261011/host-pic-refusal.log.gz` and
`pair-proof-host-test.log.gz`. Preserve the source module's actual flags;
linker arguments do not retroactively rebuild its IR. This is a host
linking diagnostic; the separate KVM differential remains separately recorded.

## Scheduler tree-removal preflight recurrence, 2026-10-13

The [scheduler removal prototype](../experiments/proto/archive/loops/fair-dequeue-verified-steps/analysis.md)
first links its diagnostic reader without `-fshort-wchar` and gets the same
`wchar_size` conflict. Raw failure:
`results/proto-fair-dequeue-20261013-preflight/reader-preflight-link.log.gz`.
Matching the source ABI repairs the link; source module flags remain intact.
`construction-preflight.log.gz` in that directory records the corrected
six-edge construction. No guest runs on the failed attempt. The regular
runner includes the matching flag, and its two successful KVM executions are
recorded separately under `results/proto-fair-dequeue-20261013/`.

The [native scalar-tail comparison/CSV](../../experiments/v-verifier/NATIVE-REGISTER-PACKETS-20261014.md) repeats the wchar-size mismatch when a generic native test object uses host defaults. Compile that unchanged C arithmetic family with the retained kernel target, short-wchar and non-PIC flags before native linking. Its first attempt never boots. A later link also loses a shared encoder path; rebuilding pinned upstream pahole1.31 (`1f2805b6`) restores it. Both failures remain compressed under `results/v-native-register-packets-20261014/`; final4,096 separate-native nine-word records match. No kernel or verifier rule changes.

## Memory-policy evaluation recurrence, 2026-10-16

The [bounded merge-policy experiment](../../experiments/eval/usefulness/budget-analysis.md)
first compiles its C predicate with Clang's default wchar width, then fails
to link the retained Linux module. Matching `-fshort-wchar` at C emission
repairs that link without deleting module flags. The initial failure and
corrected commands remain under `results/ev-eval-20261016-07/revision.log.gz`
and `policy-02.log.gz`; the adjacent evaluation CSV separates this host
failure from the later KVM loads and executions.

P’s October25 [native result-comparison fixture/CSV](../experiments/p-asm-files/change-result-predicates-20261025/analysis.md) repeats the native wchar mismatch. Replaying the saved Kbuild C command, including its forced headers and ABI flags, fixes the fixture; GNU __noinline__ spelling also avoids that header’s noinline macro. No conflicting module flag is deleted. Initial and corrected commands remain in `results/p-change-error-results-20261024/`.
