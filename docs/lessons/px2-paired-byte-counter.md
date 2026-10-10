# An 8-bit countdown lost admission despite a 0–31 source range

[Prototype and analysis](../../experiments/proto/paired-byte-counter/README.md),
[eight-row CSV](../../experiments/proto/paired-byte-counter/results.csv), raw
`results/proto-paired-byte-counter-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

A pure paired 64-bit recurrence with an odd tail compared unsigned
8/32-bit countdown counters, static/global linkage and two caller-mask
arrangements. Source count is explicitly 0–63, so either counter starts
at 0–31 and never decrements zero. Four u32 programs admitted and matched
16,384 native cases; all four u8 programs failed. No byte-counter execution
result or JIT size was obtained.

LLVM retained an i8 loop-carried value. The BPF backend decremented `w2`,
then copied it to `w5`, masked the copy with 255 and tested that copy for
zero. This added two loop instructions, growing callee slots 19→21 and
whole-program emitted slots 81→83. The 64-bit arguments, paired arithmetic
and odd tail stayed unchanged; caller bytes matched before relocation.
Retained rejection traces show `w2` near wrapped 32-bit values while the
continuing branch refines `w5` to nonzero low-byte ranges. This supports a
loss of the useful relation between the carried counter and the exit test;
it does not establish an unsound verifier analysis or incorrect execution.

The terminal diagnostic was `The sequence of 8193 jumps is too complex.`
The stock pending-path stack limit is 8,192, not a runtime iteration cap
or a static BPF instruction limit. Processed counts were 386,747 for
ascending static, 150,176 for descending static and 120,257 for globals;
all below the 1,000,000 instruction-processing budget. Maximum states per
instruction were four; total/peak states reached 5,532/5,531, 2,148/2,148
and 1,724/1,724 respectively. The u32 controls processed only 330/322/259.

Initial 8-MiB level-one logs saturated and returned ENOSPC. Re-loading
only the same four failed objects with stock statistics-only output
returned E2BIG, with identical instruction/state counts and complete
196–261-byte logs. Static logs additionally retained the earlier
`arg#0 reference type('UNKNOWN ') size cannot be determined: -22` warning;
the shared diagnostic helper selected it as the first diagnostic, so the
CSV also records the actual terminal jump error separately. All original
outputs remain retained. [Related logging lesson](px2-verifier-log-capacity.md).

The [32-bit counter control](px2-paired-counter-width.md) saved JIT bytes
without changing proof work; narrowing further to a byte instead enlarged
code and lost admission. A compiler must inspect the generated progress
value and exit test, not choose a width solely from the source range.
No verifier budget or semantics changed, and no product rule/WK gain was
claimed. Single retry verification times are observations, not a benchmark.
