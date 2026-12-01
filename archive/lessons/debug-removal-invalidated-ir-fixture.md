# A malformed no-debug fixture failed before testing the intended exclusion

A negative compiler fixture must remain valid input until the intended exclusion is reached. Removing debug attachments as text can corrupt IR syntax, turning a parser failure into apparent evidence for a later pass's refusal. [Saved attempt](../history/data/v-sret-results-20261010.tar.gz.attempts.csv).

## What happened

On 2026-10-10 the [509faa4fa recovery](https://github.com/eunomia-bpf/ebpfos/commit/509faa4fa) separated the initial malformed attempt from completed controls.
The [integer structure-return run](../history/data/v-sret-results-20261010.tar.gz.md) retains an initial `host-sret/no-debug.log` failure: `store i64 %1, ptr %0, align 8,, !tbaa !24`. LLVM rejects the duplicate comma while parsing IR, before the pass can test missing debug information. The [attempt extract](../history/data/v-sret-results-20261010.tar.gz.attempts.csv) keeps that failure separate from completed host controls.

## Cloned wrapper return type, 2026-10-14

The [count-exit prototype/CSVs](../experiments/proto/archive/loops/strnchr-exhaustion-before-cut/README.md)
first runs LLVM loop rotation while its integer-return wrapper still contains
the cloned source's pointer return. Function verification reports
`Function return type does not match operand type of return inst!` before
any KVM run. Convert the cloned returns to the wrapper's actual type before
running ordinary function passes, rather than leaving the temporary mismatch
until final module verification. The corrected preparation and final explicit
exit-copy transformation keep this failure distinct from verifier admission.
Raw `results/proto-strnchr-rotation-20261014-preflight/` retains the invalid
construction; `-01/` supplies the separate native/BPF execution evidence.

## Root cause

The input still contained an extra attachment separator. The actual LLVM 18 diagnostic is `expected metadata after comma`, which identifies a syntax error rather than the integer-record rule's exclusion. **Inference:** an unsuccessful `opt` exit alone would conflate input construction and intended rule behavior. The fixture's source-stage summary and archived malformed line identify which phase stopped. [Named attempt rows](../history/data/v-sret-results-20261010.tar.gz.attempts.csv).

## Options and trade-offs

LLVM's `-strip-debug` transforms valid bitcode and preserves unrelated metadata and executable source operations. Hand removal is initially cheap but must handle separators and attachment grammar correctly; rebuilding a whole fixture increases maintenance and risks changing the intended discriminator. These latter costs are inferred, not measured variants. Valid negative input plus a targeted rule-output assertion costs small host work and tests the actual prerequisite, fitting [Design P2/P3 Compilation](../../docs/design.md). It adds no BPF instructions, runtime fallback or stock-verifier exception, and demonstrates no source-semantic execution by itself.

## Decision and rule location

The archived fixture writer and current [test](../../tools/componentizer/idioms/test_integer_sret_abi.py) instead use `opt-18 -strip-debug` on bitcode to construct valid no-debug input. Its completed summary lists the no-debug exclusion. Preserve a syntax failure as a failed fixture attempt; it cannot count as successful rejection of the intended source shape. Use LLVM transformations to remove metadata while retaining valid IR syntax. This is host test construction evidence, not another guest execution or admission result. LS owns the lesson index.

The source fixture owns the repair and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest test scope. Raw `results/v-sret-results-20261010.tar.gz` retains the earlier failure and completed host controls; the separate guest compares actual returned records and must not be credited to this fixture repair. [Completed analysis and outcome extract](../history/data/v-sret-results-20261010.tar.gz.md).

## Notice it early

Require the fixture-construction command to succeed before running the candidate pass. Inspect the first diagnostic and assert absence of the intended lowering marker after a successful pass invocation, as the current fixture does. Keep missing-debug input valid and independent from wrong extent, capture or unsupported field shapes. [Fixture construction and assertions](../../tools/componentizer/idioms/test_integer_sret_abi.py).

## Related lessons

[Missing prerequisites are not verdicts](missing-fixture-prerequisite-not-verdict.md), [semantic negative controls](optimization-shape-versus-semantic-negative-control.md), [SRet output convention](native-sret-is-still-an-aggregate-result.md), [debug tuple construction](llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy).

## Conflicting formal debug indices, 2026-10-11

The [implicit-result control/CSV](../../experiments/v-verifier/IMPLICIT-INTEGER-RESULTS-20261011.md) initially changed argument 1's debug index to 2, colliding with the real second formal. LLVM rejected the fixture before testing ABI eligibility. The corrected exclusion uses a valid local-variable binding (argument index zero); all seven controls complete. An earlier mutator build also used protected `setArgOperand`; the public `replaceVariableLocationOp` supplies the valid location edit. Both construction failures stay separate from the completed exclusions in the compressed raw evidence.


## Parameter debug insertion recurrence, 2026-10-12

The [copy role controls/CSV](../../experiments/v-verifier/REGISTER-COPY-20261012.md) initially report `Basic Block in function 'imported' does not have terminator!` after parameter debug insertion. Insert debug values before an existing terminator explicitly; only the final LLVM-valid inputs count toward the seventeen role controls and original source-call check. A retained observer excerpt in `results/v-copy-roles-20261012/argument-roles.tar.gz` identifies the initial diagnostic; the initial full log was overwritten by the retry. This is host input construction, not a verifier refusal.


## A saved builder inserted after a terminator, 2026-10-15

The [SC exposed-CPU controls/CSV](../archive/experiments/sc-static-calls/EXPOSED-CPU-SOURCES-20261015.md)
initially use a saved builder whose insertion point follows the block's return.
The new scalar cast makes `getTerminator()` return null, causing a later
`SetInsertPoint` crash. Insert through the builder anchored before the existing
terminator; the corrected full suite and22 controls pass. The initial source,
failed run and symbolized LLVM stack remain in
`results/sc-integer-origins-20261015/evidence.tar.gz`. The optional ASan build
also lacks its installed runtime; that linker failure is not a compiler-rule
or verifier verdict.
