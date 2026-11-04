# Original module-assembly store helper

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Confirmed coverage: 86/21,462 configured functions (0.4007%), in checked
private-fixture caller contexts.** This adds `int3_selftest_callee` from
`arch/x86/kernel/alternative.c`. The source INT3 caller and arbitrary kernel
entry contexts remain unmeasured. The configured ledger now has 47 selections,
76,864 paired cases and zero differences. Complete subsystem admissions,
concurrent switches and two-view tests remain zero.

P-ASM commits `22b2b2cc` and `4ce8299f` attribute module assembly through
LLVM MC and lower immediate stores by opcode. Rebuilding their committed C++
module assembler and whole-function lifter reproduces the original module
object byte-for-byte. Its seven-byte plain helper is:

The structured source census records an exact match to the saved configured
image, LLVM C calling convention and `void (ptr)` declaration. No function
name selects the lowering. The new rule handles byte/word/dword immediate
stores and sign-extended qword immediates using decoded MC memory operands;
registers and flags are retained. The canonical ELF discrepancy remains;
this review uses the recorded image denominator and the saved original-image
source match, without replacing the persistent ELF or its BTF.

Original driver compilation, MC lifting, the committed constant-loop and
constant-pointer-offset passes, ordinary LLVM O2 and C++ subprogram placement
reproduce lifted IR, final IR and BPF object byte-for-byte. The object hash is
`d551aeb1b8adced9d37b1463826b283b0e1c59ca2d77f0622ddaf5259782454f`.
Source and final graphs have the helper and artificial driver with no external
source implementation; the actual loaded program retains both FUNC records.

Fresh canonical four-vCPU KVM stock admission analyzes **78 instructions**,
with unchanged limit 1,000,000 and max/total/peak states **0/2/2**.
The image is Linux 7.1.8 `#10`, hash
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`,
LLVM18.1.3, stock verifier source SHA
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
libbpf archive SHA is
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Historical raw paths: `results/m2-module-store-round-20261007.tar.gz` and `results/m2-module-store-round-20261007` (retired after publication). The [preserved analysis and CSV extracts](../../archive/history/data/m2-module-store-round-20261007.tar.gz.md) retain the recorded observations.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#module-store-review).
