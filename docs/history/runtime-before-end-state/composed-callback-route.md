# Callback-aware native-argument route cuts

## Change and measured result

`extract_route_units.py` runs the canonical compiler's whole-LTO callback
candidate discovery before the native cut. Stores and initializers outside
one function supply callback targets; discovering them after extraction loses
that information. It uses the existing splitter, indirect dispatch and ABI
passes, without rewriting Linux bodies or changing verifier rules.

The paired control failed BPF assembly at `callx` for 13 callback-bearing
functions; the annotated units build all 13. Of 77 previously missing route
names, 40 build using the native census addresses. Rebuilding for the expanded
route image yields 39: `vfs_get_tree` still lacks the address of candidate
`acpi_power_off`. The missing-address failure is recorded. Together with
144 retained providers there are 183 available native-argument objects.
Generated BTF stubs cover 184 names and retain 148 referenced helpers.

The latest M2 selection is `selected892-boot-audited`: 1,031 functions,
**892 compiled / 222 actual stock-verifier admissions** (115 source-bearing,
107 probe-only). This round leaves those census counts unchanged and moves
**28 -> 30 composed**. M2 independently added the 222nd admission before the
final selection; synthetic probes alone do not establish native execution.

All 183 available objects were attempted together in real four-vCPU, 3-GiB
KVM. Thirty were enabled and 28 exercised, with 1,560 compiled calls, zero
fallbacks/import calls and identical output. This diagnostic exits 1 because
153 objects are unavailable or rejected. The final admitted-set guest exits
0: **30 composed / 27 exercised / 1,128 compiled calls**, zero native
fallbacks/imports, identical BusyBox output, `first_divergence=-1`, and zero
trace overruns or drops. Call counts vary with scheduling between runs.

The additions are `special_mapping_close` (18 final calls) and
`mm_free_global_asid` (six). The former reads the real VMA and special-mapping
objects in place. Its exercised null-callback path completes in BPF; the
compiler's unbound nonnull-callback path reports a fault without completing
the result, so L1 returns to native. No nonnull callback execution is claimed.
The latter is boot-feature specialized; its live calls are counted even
though M2 classifies its synthetic entry as probe-only.

## Inputs and evidence

Linux source `f696333e3`, Clang/LLVM 18.1.3. Native census image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Reused route variant with expanded generated L1 glue, SHA-256:
`edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`.
It differs from the native census image and uses the same pinned source IR.
The incremental build compiled generated stubs and relinked the existing
build directory; no submodule edit, verifier change or budget increase.

Raw: `results/r-callback-route-20261005/`. `matching-all/` is the full
available-object diagnostic; `matching-final/` is the passing oracle.
`matching-final/calls.tsv` contains all provider counts and sums to 1,128.
`control-build.tsv`, `matching-build.tsv`, compiler logs, kernel build log
and artifact hashes retain failures and identities. Earlier runs in this raw
directory are controls/diagnostics; final claims use the matching objects.
The extraction regression test passes and checks that a target installed
outside the selected function survives the cut, with its whole-LTO temporary
removed. Obsolete build IR was deleted; images and IR remain outside results.

## M2/S handoff

Use the new frontend with the full matching IR and numeric census IDs:

```sh
python3 runtime/extract_route_units.py \
  --input <linked-ir.bc> --output <build/units> \
  --selection-file <selected-ids.txt> --splitter <native-cut-splitter> \
  --indirect-plugin <indirect.so> \
  --native-btf-functions <matching-btf-functions.txt> \
  --native-addresses <matching-addresses.tsv>
```

After generating/rebuilding stubs, derive the address table from that image's
`System.map` and re-extract/rebuild callback providers with it. Passing the
native census address table to a different route image gives wrong callback
comparisons. `entry.py --indirect-plugin` must use that same address table.
The existing section/machine/P, ABI, wide-arithmetic, address-only argument
and typed shared-accessor passes remain in the route build.

Current full object directory:
`.build/r-f696-route/callback-entry/matching-available/`.
Passing set: `results/r-callback-route-20261005/matching-selection/admitted-objects/`.
Generated stubs, saved BTF signatures, shared names, matching units and
addresses remain under `.build/r-f696-route/callback-entry/`.
Use `select_verified_routes.py` with the latest completed cut coverage and
the diagnostic console to select the next final package.

U's `485ed5bf` supplies program context to the standard field-access hook,
but installs no field-write authority. Existing staged outputs remain
transitional; direct owned-field stores still need load-time binding. S owns
load/attach/direct entries; V owns type recovery. Arena isolation is not
verification.

## Final per-function compiled calls

| Function | Calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 26 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 73 |
| `bprm_stack_limits` | 4 |
| `calc_wheel_index` | 8 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 25 |
| `copy_from_kernel_nofault_allowed` | 8 |
| `d_flags_for_inode` | 6 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 80 |
| `fault_in_kernel_space` | 232 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `ksoftirqd_should_run` | 0 |
| `mm_free_global_asid` | 6 |
| `rcu_is_cpu_rrupt_from_idle` | 369 |
| `rw_verify_area` | 59 |
| `set_normalized_timespec64` | 6 |
| `shmem_file_open` | 5 |
| `sigaction_compat_abi` | 13 |
| `special_mapping_close` | 18 |
| `timestamp_truncate` | 48 |
| `tracefs_d_revalidate` | 18 |
| `vruntime_eligible` | 30 |
