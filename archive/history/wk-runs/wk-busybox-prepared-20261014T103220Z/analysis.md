# Prepared BusyBox batch

This partial batch loads 64 already prepared root objects from
`results/wk-busybox-open-scope-20261014T093522Z` using its frozen compiler/loader, matching image,
four guest CPUs, 4,096 MiB and unchanged verifier limits. No source unit is
compiled or changed. The parent remains active and can reuse the exact P9
receipts; no total admission or closure result is claimed. Entries never run.
Raw: `results/wk-busybox-prepared-20261014T103220Z/`. [Key counts](counts.csv). **10/64 selected own bodies admitted**; closure remains unmeasured. Every terminal triplet and named success replays from compressed raw. [Named verdicts](functions.csv), [normalized causes/owners](causes.csv). This selection is prepared-object availability, not a representative sample or full cohort result.

Actual compiler `9f631f46a`, L1 image `2ffcf02c2e54`, BTF
`bfa8c9a99cbd`, four CPUs / 4,096 MiB, unchanged limits. One guest batch
issued 64 new loads with zero cache hits and zero recompilation. All **64**
parent ELF hashes and object-specific authority protocols independently match
the child receipt keys (`parent-reuse-audit.json.gz`); the parent can reuse
these exact records. Its source units, input image and native boundary remain
fixed. No entry or BusyBox workload executes.

The same selected names had 10
own-body admissions in completed scope `065004Z`: **0 gained,
0 lost**. [Named movements](cohort-changes.csv). Compiler/image/BTF
and boundary differ, so this is not isolated rule attribution. Missing own-body
admission by owner: {'SC': 6, 'U': 6, 'V': 42}. Outcomes: {'not_checked': 12, 'rejected': 42, 'admitted': 10}; not-checked
bodies remain unmeasured. The selected fraction and movements do not replace
the full scope's eventual closure result. Generated guest files and links will
retire only after this analysis and all extracts are pushed; compressed raw
triplets and cache receipts remain.

The retained `__hrtimer_setup` tail terminates at instruction48 with
`callback function not static`; the parser previously reported `no_diagnostic`.
The generic diagnostic reader now recognizes that exact post-instruction
message and classifies the checked BTF linkage requirement as V's
`global_linkage` cause. Kernel `check_ld_imm()` requires `BTF_FUNC_STATIC` for
this callback address; no verifier rule or function linkage is changed here.
All64 compilation/admission/named-verdict flags remain identical, including
the ten admissions. Sixty-three host reporting controls pass; there is no new
compilation or KVM replay. Prior extracts, all original raw triplets, the
corrected rows and the actual readback are compressed in `terminal-diagnostics/`.
