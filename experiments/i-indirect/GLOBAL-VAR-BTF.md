# Global variable BTF image handoff

The canonical and native typed-binding builders now use
`scripts/pahole-globals.sh`, which adds upstream pahole's `global_var` feature
to normal Kbuild flags. `scripts/build-pahole-globals.sh` builds dwarves v1.31
(`1f2805b6eef104df3125143c949b391f6122e5b9`) and the repo's generic ELF-storage
and duplicate-placement encoder fix. Types come from DWARF; a VAR must match
an actual ELF object by name, section, address and size. Assembly-only objects,
optimized stale types and function-local statics remain honest omissions.
No verifier rule, budget, native body, or BPF object is changed.

On a306's native debug image, unpatched upstream `global_var` emitted
9,392 VARs but six overlapping DATASEC placements. Stock BTF validation in
four-vCPU KVM rejected it at a duplicate `linux_banner` placement, `-EINVAL`.
The patched encoder emits **8,815 VARs versus 236 in the original image**,
zero overlaps, and **passes stock BTF_LOAD in four-vCPU KVM**. Raw evidence:
`results/i-global-var-btf-20261005/{upstream-kvm,checked-kvm}/`.
Reproduction:

```sh
scripts/build-pahole-globals.sh
scripts/pahole-globals.sh --btf_encode_detached=checked.btf \
  --btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs \
  --lang_exclude=rust -j2 /path/to/native/vmlinux
sh experiments/i-indirect/run-global-var-btf-kvm.sh /path/to/bzImage checked.btf results/btf-check
```

A binary-BTF diagnostic finds the previously missing first extern name for
**284 of R's 297 5ed rows**; 13 remain absent. This crosses source/runtime
snapshots and is a coverage diagnostic, not 284 verifier admissions or a
running delta. R's active a306 native build already records the wrapper in
`results/r-unified-a306-20261005/native/native-build-command.json`.

M2 published the matching-image **12cafedb2** pin in `561a0c96`: **1,004
BusyBox-executed functions / 110,667 calls**, **8,815 VARs**. Image, IR, maps,
BTF, actual feature bits and KOperation IDs are under
`/workspaces/canonical/20261005-12cafedb2/`; the trace is retained there.
R's active matching-source a306 native round has **8,820 VARs** and records
the wrapper in its build command. Its compiler and runtime metadata were
frozen together; use its complete load and composed verdicts for the new
end-to-end measurement.

A separate four-vCPU KVM diagnostic loads **all 730 unchanged 5ed objects**
on the a306 global-VAR runtime. First missing-variable failures fall
**297 -> 43**, clearing **254** rows past that barrier. Raw admissions stay
**12 -> 12**; no program is attached or executed. Old embedded KOperation
IDs belong to another image, so these admissions cannot establish semantic
coverage or authorize composition. Most cleared rows next encounter native
call permission, loader or verifier barriers. Raw evidence and the full
per-row comparison:
`results/i-global-var-btf-20261005/{compatibility-load,compatibility-summary.json,cleared-variable-rows.tsv,remaining-var-names.json}`.

The remaining 43 first variable failures span 19 names, including `jiffies`
(15), `phys_base` (7), `init_mm` (5), linker symbols and function-local static
storage. A missing or optimized-away DWARF allocation is not given a guessed
type or address. M2 independently measured the same **43** missing-variable
rows in the refreshed 12cafe unchanged-object control; that runtime has two
additional raw admissions and is also not a composed measurement.

Pending callback-naming experiments were reverted on the task switch. Their
completed host diagnostics and interrupted native build remain archived in
`results/i-native-btf-names-20261005.tar.gz`; no complete kernel or cohort
execution is claimed. The existing committed source/native address resolver
remains available for the subsequent 44-address cluster.

Measured end-to-end change so far: **compiled +0, admitted +0, running +0**;
the latest completed 5ed result remains **730 compiled / 12 admitted /
11 running**. New matching-image unified counts are pending. Product-path
Python/regex added or restored: **0 / 0**.
