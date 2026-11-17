# `call unknown#0`: 448 rows, one lowering gap

Census `raw/verified-census-20261117T122029Z` batches 000-011. Every row's
retained log contains `call unknown#0` and ends with

```
program of this type cannot use helper bpf_unspec#0
```

## Source shape

`__arch_hweight64` (`kernel/arch/x86/include/asm/arch_hweight.h:44`) is

```c
asm_inline (ALTERNATIVE("call __sw_hweight64",
                        "popcntq %[val], %[cnt]", X86_FEATURE_POPCNT)
                        : [cnt] "=" REG_OUT (res), ASM_CALL_CONSTRAINT
                        : [val] REG_IN (w));
```

`ALTERNATIVE` expands to an `asm goto` whose two blocks are the two strings.
The lowering turns the whole construct into one `call`, and the callee has no
BTF prototype, so the verifier reads the call target as `unknown#0` and the
helper id as `bpf_unspec#0` - a program-type refusal, not a register or bounds
one.

## Why it matters

448 rows is the largest single family after the option-A cohort, and unlike
the budget families it needs no queue setting: one lowering change (give the
`asm goto` block's `call __sw_hweight64` a real callee, or lower `popcnt` as
an instruction) moves all of them. The other `ALTERNATIVE` users
(`cpufeature.h:101`) are the same shape.

## Not started

The lowering lives in `tools/componentizer/whole_kernel/bpf_codegen.cpp`, whose
`sourceFieldPath` already names `asm:` operands but resolves no call target
through an `asm goto` block. Any change here needs a native-set rebuild before
it can be measured, so it goes after 922.
