# Retain scalar field widths in short bulk initializers

A source `memset` of a verifier register's first 24 bytes becomes eight-byte
stores that cross two four-byte native fields. A bulk-address NULL check alone
advances to that field-boundary refusal. The generic compiler rule now splits
constant, nonvolatile fills at known scalar boundaries before target store
selection. It retains every byte and repeated fill value, without claiming
atomicity. Unknown storage, dynamic lengths and existing volatile/atomic
operations keep their ordinary checks and semantics.

A complete, literal-zero union word can become an explicit zero store only
when no pointer alternative is partially covered. Nonzero fills and packed,
overlapping partial-pointer alternatives retain opaque memory operations.
The existing source-write collector describes those exact representation
writes; it adds two eight-byte rows per function at offsets 8 and 16, with
zero removed rows. This grants no pointer read, non-null field, active union
arm, lifetime or additional ownership. L1 still checks the stored value and
current function's authority. No kernel, registration or budget changes.
[Authority delta](authority-delta.csv), [compiler controls](compiler-controls.csv).

The matched two-function before/after uses the same original configured C,
image, source authority producer and other passes: **0/2→2/2 body admissions**
in two KVM guests. Four earlier admission guests retain the initial nullable
write, field-width refusal and first incomplete union lowering. The existing
address check sees the new explicit scalar stores; these two successful
objects use the earlier e8249bf72 NULL pass, not V's newer bulk-guard rule.
The separately captured bulk-guard candidate is V's now-committed 01cd741f3.
[Every admission](admissions.csv).

The corrected entry pilot boots native Linux separately and passes **44
workload windows over four KVM boots**. Both replacements activate and restore;
the observed arm records **32 compiled __mark_reg_unknown calls and 192 compiled
mark_reg_invalid calls**. Each arm submits 416 BPF programs, accepts 224 and
refuses 192, including bounds and released-pointer controls; none is executed
or attached. All ordinary BusyBox, file, pipe, process and other jobs pass.
Across the four arms this is 1,664 checked requests, 896 accepted/768 refused.
This is bounded differential evidence, not general source equivalence.
[Actual differential](differential.csv), [pilot summary](pilot-summary.csv).

The first four-boot entry attempt has **zero active replacements**, despite
passing workloads, and receives no compiled differential or timing credit.
Its archived loader selected FENTRY; the same two objects/tables in the later
three-root diagnostic use the committed REPLACE context and load. The live
image's terminal-instruction registration requires that replacement context.
The diagnostic also activates the previously working VMA predicate. A fresh
four-boot two-root pilot without its print then passes. Object/table bytes
are identical across these attempts; the frozen controller sources preserve
the actual context difference. No new loader/kernel rule is invented here.
The primary timing study freezes the corrected source dependencies.

Fourteen compiler cases pass, including zero/nonzero fills, packed overlapping
pointer alternatives and untouched unsupported inputs; native execution before
and after matches **7,680 byte states**. The preceding 20 scalar-width controls
also pass with all other operations unchanged. Host controls are compiler
checks; the execution claims above come from real KVM.
[Readback](readback.csv). Containing WK acceptance remains pending. Source
annotations added: **0**.

Raw: `results/u-overhead-new-witnesses-20261019/`, specifically
`{verifier-source,bulk-verifier,width-before,width-after,width-before-v2,width-after-v2}/`
and `{entry-pilot,entry-diagnostic,entry-pilot-v2}/`. All source/build failures,
commands and logs remain compressed. `bulk-width-source.tar.gz` retains the
exact isolated pass/field/entry sources, binaries and measurement dependencies;
`bulk-width-controls.zip` and `bulk-width-inputs.zip` retain tests and selected
original/terminal/prepared artifacts. Their full source/CRC checks pass.
Canonical whole IR, BTF and images are referenced in place. LLVM18.1.3/BPF
and L1 Linux7.1.8 retain their actual generic verifier extensions and unchanged
2,048-subprogram/one-million-instruction limits. The subsequent main timing
comparison is reported separately, without promoting this pilot to a price.
