# Identity queries and the personality entry

The original personality wrapper now has a real-entry comparison: **eight KVM
boots/120 complete windows** pass with 1,632 retained samples, 54 common
non-suspended classes and zero observer recursion losses, unmatched returns,
migrations or read failures. Its observed body medians round to 40→40 ns in
both repeats. The unchanged-personality query's ordinary 256-call windows add
**1.170/1.193 ns per request** (49.926→51.096 and 49.922→51.115 ns).
The root grows 9→29 instructions and 39→103 bytes, with two NULL guards,
no native calls and no loop state. Rounded body equality does not establish
zero overhead. [Repeat body costs](scale-function-repeats.csv),
[request costs](scale-syscall-costs.csv), [code counts](scale-code-counts.csv).

The same 42 fixtures and five jobs run in separate native/compiled and
ordinary/observed guests, with both arm orders. Syscall words, results and
fixed-page output checks match. BusyBox, files, pipes and process creation
pass; their probe-free ratios vary by repeat. These profiles replace only the
personality wrapper; other fixtures are explicitly uncredited native controls.
Body probes and dispatch are separate costs. One monotonic clock and the TSC
clocksource are checked in both forms. The syscall query returns the existing
`ADDR_NO_RANDOMIZE` personality rather than changing it.
[Workload ratios](scale-workload-ratios.csv), [observer cost](scale-observer-cost.csv).

Nine selected original functions compile from the configured Linux C against
the retained RT image. Five admit, but only personality has a prepared real
entry. Four identity getters lack native BTF function entries despite having
ELF text symbols; source admission is not entry execution. Four other wrappers
refuse because their actual native callees are absent: `ksys_unshare`,
`ksys_dup3`, `do_mseal` and `__vm_munmap`. Their fixture timings receive no
compiled credit. [Source and entry outcomes](source-outcomes.csv).

A read-only audit confirms those four native BTF entries are absent in ten
available images. An eleventh image was retired by its owner after the earlier
helper audit; this lookup fails to open it and supplies no BTF verdict. A
follow-up four-source attempt incorrectly selects that unavailable image and
stops at source-image intake, with no KVM boot. Missing diagnostic output is
retained, not described as a type rejection. No canonical image is copied or
recreated for this attempt. [Actual lookup results](native-entry-btf.csv).

One admission KVM and four pilot boots precede the main comparison. The pilot
passes 20 windows/272 samples with the same single active and sampled function;
its prices are excluded. [Pilot counts](pilot-summary.csv). Current union
coverage becomes **205/274 body prices, 209 sampled and 215 active**; two more
have matched suspended wall spans and 69 body prices remain missing. Main
comparisons and helper diagnostics total 140 KVM boots/2,460 passing windows;
admissions, pilots and failures stay separate. Source annotations added: **0**.
No compiler, kernel, native registration or verifier rule changes in this study.

Raw: `results/u-overhead-identities-20261019/{source,pilot,primary,getters-source}/`.
The unavailable-image attempt has no execution evidence. `derived-inputs.zip`
retains only the nine selected original/lowered units, load objects, field
authority, the prepared personality graph and pilot extracts. The source
commands use the same frozen orchestration and repaired compiler recorded in
the [query study](../scale-queries/analysis.md); actual consumed inputs, sources,
verifier logs and guest output remain compressed. Compiler: LLVM 18.1.3/BPF;
image: inherited L1 Linux 7.1.8 with its approved generic checks and unchanged
2,048-subprogram/one-million-instruction limits. This remains a partial-kernel
measurement, not a completed compiled-OS overhead result.

The main report's 22 tables replay byte for byte; eight actual native/JIT
roots are inspected. All 49 report-test invocations (22 distinct controls)
pass. The current attribution's 66 rows equal their source repeats, all 69
missing names retain their 308 recorded outcomes, and four consumed/derived
archives pass CRC. [Readback](readback.csv). `comparison-inputs.zip` freezes
the readers, selected code text and attribution/remaining source tables.
