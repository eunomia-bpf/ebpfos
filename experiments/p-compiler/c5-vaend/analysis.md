# C5: borrowed x86 argument lists

This experiment asks whether one generic source-ABI rule can clear the
`va_end` compile-failure class and add real Linux bodies to the trusted or
verified tier. The October 29 own-function records rank storage first, owned
by P, followed by this unclaimed operation class. Selection includes every
record with the failing operation, across source files.

The shared retargeting pass now preserves the SysV x86-64 argument-list copy
as its complete 24-byte copy and removes its no-op cleanup, matching the
[upstream LLVM x86 lowering](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/X86/X86ISelLowering.cpp).
Windows calling-convention entries retain their original operations.
`va_start` reaches the BPF backend unchanged. No Linux source, verifier rule,
KOperation or ordinary call-path check changes.

Inputs are the retained October 29 prepared image and its complete failure
class. Compilation uses Clang/LLVM 18.1.3 and the repository's modified
upstream BPF target. Source admission runs in real KVM with the matching
`/workspaces/wk-inputs/w2-context/bzImage`. The differential control runs in
KVM with P's C4 native-pools image: constructed INTEGER argument lists cover
register, stack and crossing cases against a real native variadic C caller.
The [configuration](config.json) records inputs and recipes; reusable input
links and the one compiler variant remain under `/workspaces/compile2-inputs`.

| Complete source-operation class | Compiled | Verified | Trusted | Native |
|---|---:|---:|---:|---:|
| Before | 0 | 0 | 0 | 71 |
| After | 3 | 0 | 3 | 68 |

The newly emitted bodies are `devm_kvasprintf`, `kvasprintf` and `pointer`.
All three load in the matching guest and have nonzero JIT code. The remaining
bodies fail at `va_start` and stay native as whole functions. The separate
trusted differential control matches all 4,096 native comparisons. Its
ordinary load retains the actual stack-boundary verifier refusal. These are
bounded differential results, with no safety proof claimed for trusted code.
[Per-function outcomes](functions.csv) and [every KVM run](results.csv) retain
counts, verdicts and guest wall times.

The first source-admission attempt used a newer AOT kernel and exposed stale
KOperation IDs; it is diagnostic only. The final run uses the original
matching kernel. That kernel lacks the newer relocatable JIT export API, so
the exporter exits nonzero after successful loads; export failures are kept
separate from admission and the reported JIT sizes. Source Linux bodies are
loaded and JIT-compiled, without execution or live replacement claimed for
them. The executed control tests the generic list operations. Closure-complete
and current running-image totals await WK's census.

Reusing an early raw destination overwrote ordinary output copies. All
original per-run archives and consoles survived in the common transport and
are recovered under `results/compile2-vaend/recovered/`; the final runs have
separate raw directories. An initial full test run failed in concurrent
retention/import, state-admission and cache work. The current focused rerun
passes all 21 tests from those files, and the complete retry passes 1,742 host
and 359 compiler tests (14 skipped, 135 deselected, 198 unsupported).
Raw evidence remains under `results/compile2-vaend/`.

This closes the copy/cleanup class repair with three additional trusted
source bodies in the retained whole-image cohort. C5 remains open for the
remaining backend and compiler classes.
