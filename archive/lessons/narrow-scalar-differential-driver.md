# The scalar diagnostic excluded original narrow arguments

An execution harness can reject a valid source ABI before reaching the compiler or verifier. If its argument-width filter is narrower than its existing conversion supports, an original Linux function stays untested even though its emitted object may already admit.

## What happened

On 2026-10-10 [83770964](https://github.com/eunomia-bpf/ebpfos/commit/83770964) recorded the following driver failure and corrected original-function execution.

The differential driver accepted only i32/i64 arguments, although its request-word conversion already used `CreateZExtOrTrunc` to the original argument type. Testing the original `bpf_opcode_in_insntable` (i8 argument) exited with status 2 before either guest ran. Accepting integer widths 1–64 lets that existing conversion exercise the source ABI.

The repaired driver ran 4,096 inputs in separate native/BPF KVM guests, covering all 256 byte values. All six observed words matched; the original global function was independently accepted, with six body slots and twelve processed verifier instructions. Limits were unchanged.

The distinct stale expected-gain finding is recorded in
[the current baseline before a candidate](current-baseline-before-candidate.md).

Evidence: [raw archive](../../results/v-selected-tables-20261010.tar.gz), `summary.json`, `differential/commands.json` (initial driver failure), `differential-baseline/{comparison.json,stock-verifier.log,native-kvm.log,bpf-kvm.log}`, and `candidate.patch` / `views/summary.json`. The compiler candidate remains a diagnostic; the committed change is the driver width filter. See [zero-gain probes](zero-gain-probes.md) for the existing rule against treating such probes as cluster repair.

## Root cause

The harness's eligibility filter excluded narrow integer arguments even though its conversion already retained the original LLVM argument type. The status-2 exit was orchestration refusal before guest execution, not source compilation or stock rejection.

## Options and trade-offs

Widening or wrapping the source signature could alter its ABI and would avoid testing the actual export. Accepting supported integer widths and using the existing width conversion is a small harness correction that preserves the original body, signature and caller conversion. Wider-than-64 and noninteger inputs still need their own supported handling rather than silent coercion. It changes neither stock rules nor product runtime performance. This supports [Design P4 Measurement](../../docs/design.md); the 4,096-pair equality is evidence for this original scalar function, not a full-image gain.

## Decision and rule location

The [scalar differential driver](../../tools/componentizer/whole_kernel/scalar_test_driver.cpp) accepts integer widths 1–64. [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own original-source comparison and honest setup failures. The diagnostic change adds no product admission condition.

## Notice it early

Compare the requested function's actual signature with harness eligibility and conversion code before interpreting an exit. Test the whole byte domain and retain the pre-guest failure alongside the accepted original function's named verifier log.

## Native inline instructions, 2026-10-10

The old scalar driver also exited with status 2 for the original
`intel_pt_validate_hw_cap`: its non-intrinsic-call filter rejected the source's
inline `tzcnt`. The native arm now accepts source inline instructions; the BPF input must
already contain the ordinary compiler lowering. Residual BPF assembly and
unavailable callees remain rejected. This extends diagnostic coverage without
changing a compiler memory or call contract.

Evidence: [raw](../../results/v-constant-fields-20261010.tar.gz),
`native-before-command.json`, `native-before.log`, `source-lifted-with-btf.log`,
and `differential-original/commands.json`. The original function independently
admits and matches 4,096 separate native/BPF KVM pairs with zero-initialized
capability words. Ordinary native optimization reduces that zero-data oracle
to a constant return (`artifacts-original/native-source-disassembly.txt`);
this run does not exercise native `tzcnt`. A separate varied-input control
tests immutable-field folding and both result values.

## Related lessons

[Scalar entry extension](scalar-entry-extension.md), [current baseline before a candidate](current-baseline-before-candidate.md), [required test input](test-runner-required-input.md), [source caller observations](source-caller-observations.md).
