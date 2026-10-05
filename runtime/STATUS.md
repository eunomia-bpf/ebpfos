# Lane R status

- L1 admission, atomic epochs/drain and rollback work. `make kvm-test` last
  passed 10/10 in four-vCPU KVM: `results/kvm-test-20261003T232442Z/`.
- Latest pinned f696 cut: **892/1,031 compiled / 222 actual admitted**,
  115 source-bearing / 107 probe-only. Empty loader success excluded.
  `/workspaces/canonical/20261004-f696333e3/selected892-boot-audited/`.
  Synthetic-entry source presence does not prove native arguments/execution.
- `extract_route_units.py` discovers callback targets on whole LTO before
  splitting, matching the canonical frontend. The regression test retains
  a callback installed outside the root and removes the large temporary.
- Paired callback controls: **0/13 built -> 13/13 built**; controls fail at
  `callx` assembly. Of 77 missing names, 40 build with census addresses;
  **39** rebuild for the expanded route image. `vfs_get_tree` retains its
  missing `acpi_power_off` address failure. There are **183** route objects.
- BTF represents **221/222** admitted names; `slab_alloc_node` lacks a FUNC.
  Expanded generated stubs cover 184 names; 148 used helpers registered.
  No submodule edit, verifier change or budget increase; incremental rebuild.
- Matching all-183 four-vCPU diagnostic: **30 admitted / 28 exercised /
  1,560 compiled calls**, zero fallback/import calls, matching output.
  Exit 1 from 153 unavailable/rejected objects; final subset below passes.
- Final four-vCPU, 3-GiB KVM: **30 composed / 27 exercised / 1,128 compiled
  calls**, zero native fallbacks/imports, identical BusyBox output, zero
  trace drops/overruns, first divergence -1, guest exit 0.
- Additions: `special_mapping_close` **18 calls**, `mm_free_global_asid` **6**.
  The close's null-callback path ran; unbound nonnull callbacks fault to
  native. No nonnull callback execution claimed. ASID is feature specialized.
- Raw: `results/r-callback-route-20261005/{matching-all,matching-final}/`;
  counts `matching-final/calls.tsv`; API/result `composed-callback-route.md`.
- Route image differs from native census image; SHA-256
  `edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`.
  Callback objects use this image's address table; builds reuse one variant
  directory. Obsolete IR removed; images/IR remain outside results.
- This round: **892 -> 892 compiled / 222 -> 222 admitted / 28 -> 30 composed**.
  Census cited, not a simultaneous 892-object reload. M2 independently added
  one probe since the prior 221-admission snapshot.
- U `485ed5bf` adds program context to field access, without write grants.
  Next: direct owned-field writes once load-time authority lands; staged
  outputs remain transitional. Source ABI promotion also remains a gap.
  S owns load/attach/direct entries; V types. Arena isolation is not verification.
