# CPUID masking did not emulate legacy bit-count instructions

On this AMD/KVM host, masking advertised BMI1 and ABM changed both raw
CPUID and Linux feature bits without changing TZCNT/LZCNT result or flag
semantics. A guest configured to advertise an older feature set therefore
did not test the old hardware interpretation of these instruction bytes.

## What happened

[091c2a96](https://github.com/eunomia-bpf/ebpfos/commit/091c2a96facb58ed24dbcb9df314915421237764)
published these controls on 2026-10-10.

The [prototype analysis](../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/measurements.csv)
cover two sequential real four-vCPU KVM boots on 2026-10-10, using QEMU 8.2.2,
AMD EPYC 7R12 and the existing Linux `b809cfaaf37b-dirty #63` image. Each boot
executes 768 native register cases / 384 hard timers: BSF/BSR/TZCNT/LZCNT,
32/64 bits, six inputs and eight tied-output trials in task and IRQ contexts.
Fixed assembly bypasses feature selection; disassembly retains all forms.

With `-cpu host`, CPUID BMI1/ABM and Linux's corresponding bits are all 1;
with `-cpu host,-bmi1,-abm` they are all 0. Nevertheless, all 384 prefixed
cases per boot match modern count values and CF/ZF. Of these, 288 distinguish
count from scan and 96 are compatible with both profiles. None matches
only scan. All 768 paired semantic observations agree across boots.
Zero count inputs return width with CF=1/ZF=0, and TZCNT(1) returns zero
with ZF=1 versus BSF(1)'s ZF=0. Native zero BSF/BSR retain the tied full
destination in all 64 controls per boot, but that destination and CF remain
undefined architecturally. All context checks pass; operation medians are
30–40 ns including clock/flag capture, not cycle costs.

Raw `results/px3-bit-count-cpuid-mask-20261010-01/` and
`results/px3-bit-count-cpuid-mask-20261010-02/` retain compressed logs,
modules/disassembly, build inputs, launch commands and audit summaries.
Both archives pass full checksums; all 1,540 semantic records match the
1,544-row CSV, which also preserves CPU and exit records. Neither boot
has a build warning, guest warning, watchdog notice or extraction failure.

## Root cause

The [Intel TZCNT reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=683)
describes interpretation as BSF on processors lacking TZCNT support;
the [LZCNT reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=651)
describes interpretation as BSR when LZCNT is unsupported. Those are hardware
support conditions. This measured feature mask did not reproduce them.
Inference: using the mask alone as an old-CPU instruction test could accept
an incorrect compiler lowering, particularly on zero or flag-sensitive paths.
The observation does not establish how other instructions or other KVM
hosts respond to feature masks, and no genuinely older processor ran here.

## Options and trade-offs

Feature masking is inexpensive and can test configured software selection,
but these fixed encodings still use the observed host instruction semantics.
Matching older hardware would test the fallback directly at greater setup
cost; it was not run. A software instruction model would add a separate
semantic implementation and would not supply the native Linux oracle or
stock admission. Portable arithmetic lowering needs its own defined-source
and backend argument; replacing undefined scan outputs with observed retained
values could invent verifier bounds. No replacement or speedup was measured.
[Measured choices and limits](../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/analysis.md),
[Design Compilation](../../docs/design.md).

## Decision and rule location

Separate configured feature selection from instruction execution semantics
when interpreting results. Inspect emitted encodings and compare defining
values and flags; a mnemonic or a hidden CPUID bit alone does not establish
legacy execution. Matching old hardware remains an unmeasured control.
Portable arithmetic must preserve defined source zero behavior and final
backend selection, as explained in [bit-count backend reformation](bit-count-backend-reformation.md).
Observed legacy zero destinations do not justify a verifier range.
[Design compilation and KOperations](../../docs/design.md) owns configured instruction
semantics; this lesson records a testing limitation, not a new product rule.
No verifier, JIT, compiler or kernel source change was made by this prototype.

## Notice it early

Check CPUID and Linux bits on the executing CPU, retain actual encodings,
and choose values/flags that distinguish count from scan. The [CSV](../../experiments/proto/archive/native-abi/bit-count-cpuid-mask/measurements.csv)
keeps 96 ambiguous cases per boot separate from 288 distinguishing ones.

## Related lessons

[Bit-count backend reformation](bit-count-backend-reformation.md),
[count range reformation](population-count-range-reformation.md),
[complete register coverage](fixed-register-operand-coverage.md).
