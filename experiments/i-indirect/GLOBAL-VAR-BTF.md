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

M2: the currently running 4bce refresh started before this change. Reuse the
private canonical build with the new wrapper, capture a fresh matching-image
trace and publish a distinct metadata pin. Native addresses, VAR/FUNC IDs,
feature bits and KOperation descriptor IDs must come from that image.
R: the next instrumented-native build uses the wrapper automatically; retain
the complete load and composed verdicts to measure the resolve cluster.

Pending callback-naming experiments were reverted on the task switch. Their
completed host diagnostics and interrupted native build remain archived in
`results/i-native-btf-names-20261005.tar.gz`; no complete kernel or cohort
execution is claimed. The existing committed source/native address resolver
remains available for the subsequent 44-address cluster.

Measured end-to-end change so far: **compiled +0, admitted +0, running +0**;
the latest completed 5ed result remains **730 compiled / 12 admitted /
11 running**. New matching-image unified counts are pending. Product-path
Python/regex added or restored: **0 / 0**.
