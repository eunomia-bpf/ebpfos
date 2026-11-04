# Argument lowering rejected an unchanged pointer result

A variadic argument-storage transformation can be valid for a pointer-returning callable without proving that every consumer may dereference its result. Rejecting the transformation on the return kind alone blocked source calls whose result representation it did not change. [Observed callers and control](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

## What happened

On 2026-10-10 [a028b3bf](https://github.com/eunomia-bpf/ebpfos/commit/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b) changed the C++ SysV integer/pointer varargs rule from void-or-integer results to its existing word predicate, retaining the original LLVM result type. It also preserves `ebpfos.source.value-abi` or the original debug prototype on the replacement definition. `nbcon_kthread_create` and `logfc` then compile through WK's normal assembly/codegen checks, after both before arms fail at argument codegen. [Actual pass change](https://github.com/eunomia-bpf/ebpfos/blob/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b/tools/componentizer/idioms/native_varargs.h).

The [report/CSV](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md) records 1,032 host pointer-result comparisons and 4,096 separate native/BPF KVM pairs with six matching output words and 4,096 distinct results. The scalar control body independently verifies at 344 processed instructions. LLVM 18.1.3/BPF v3 and unchanged stock rules/budgets use separate canonical native and test-run Linux 7.1.8 #108 guests. Returned-object reads and arbitrary pointer identity are unproved; no real Linux load loop or whole-image admission delta occurs. Raw `results/v-varargs-results-20261010.tar.gz` retains the first wrong-root-name guest (zero BPF cases), missing-WK-environment host attempts and corrected final commands.

## Root cause

Eligibility unnecessarily coupled an argument-storage change to a scalar-result restriction. Replacing a definition also needed to carry its logical source prototype independently of its physical call storage. Neither correction supplies a new pointer provenance fact. [Implementation and result scope](https://github.com/eunomia-bpf/ebpfos/commit/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b).

## Options and trade-offs

Keeping the restriction is inexpensive and leaves the two calls blocked. Transporting the original pointer type and logical prototype preserves the supported Linux calling convention with small C++ work; ordinary stock pointer/lifetime checks remain. Converting the result to a number and recasting would require origin/lifetime evidence and can lose safety facts. An offset-result ABI needs an independently proved source protocol and adds loads/call work. A native variadic fallback conflicts with the all-compiled design. The control measures equality of nullness/scalar effects, not allocator behavior or a runtime speed improvement. [Design Compilation/Types/P3/P4/P6](../../docs/design.md), [scoped evidence](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

## Decision and rule location

`lowerNativeVarargs` owns eligibility and source-prototype preservation. [Design](../../docs/design.md) owns faithful ABI lowering and typed linking; [pointer-return globals](pointer-return-globals.md) retains the separate admission barrier. Two real callers now compile; WK admission and closure gain remain pending. [Analysis](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

## Notice it early

Compare which arguments/results a transformation actually changes against its exclusions. Inspect replacement definitions and extracted logical prototypes. Keep successful emission, independent scalar checks, pointer dereferences and whole-image admission as separate observations; retain a missing-root execution attempt as zero cases. [Before/after and failed/final controls](../../experiments/v-verifier/VARARGS-RESULTS-20261010.csv).

## Related lessons

[BPF call ABI](bpf-call-abi.md), [pointer-return globals](pointer-return-globals.md), [global verdict attribution](global-verification-attribution.md), [scalar argument lifetimes](scalar-argument-packet-lifetimes.md), [already scalarized records](scalarized-integer-record-arguments.md).
