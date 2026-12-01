# Canonical-set function routing, 2026-10-03

The canonical BusyBox set contains 999 functions, with 260 BPF objects and
101 stock-verifier admissions in the latest matching-image census. This route
trial starts from its kernel revision `515e6c58c` and adds the L1 function
route implementation at kernel commit `058d3fb9f`; the source function bodies
are unchanged. Its own linked LTO IR and BTF were saved with the route image
under `/tmp/r-canonical-route-20261003/`. The image SHA-256 is
`33e1beddc37949ce4b92333953e6c33fec992fe38b9ac9b67e4df8b3c5d12542`.

`runtime/select_verified_routes.py` joined the 101 admitted names to the
route image's BTF. It selected **93** scalar/pointer ABIs for generated
stubs. Five by-value struct ABIs and three missing BTF functions remain
unsupported (`results/r-canonical-route-20261003/selection-image/`). The
generated C compiled, and all 93 saved signatures matched the final image's
BTF. This is ABI eligibility, not provider admission or live execution.

The closure splitter extracted source and referenced globals from the route
image's own LTO IR. `entry.py` linked twelve of those units to real-argument
entries. All twelve passed the stock verifier and ran in a real four-vCPU,
3-GiB KVM guest. The workload was the usual BusyBox pipe and file read plus
creation and read of a fresh `/testnull` character-device inode. Native and
substituted output was exactly `EBPFOS\nhello from the initramfs\n`, with
`first_divergence=-1`, zero native fallbacks and zero trace drops/overruns.
Raw: `results/r-canonical-route-20261003/twelve-integrated/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 28 |
| `__x64_sys_rseq` | 7 |
| `arch_cpu_idle_exit` | 63 |
| `calc_wheel_index` | 8 |
| `d_op_flags` | 10 |
| `exact_match` | 1 |
| `inode_just_drop` | 11 |
| `irq_fpu_usable` | 3 |
| `rcu_is_cpu_rrupt_from_idle` | 117 |
| `rw_verify_area` | 54 |
| `set_normalized_timespec64` | 16 |
| `sigaction_compat_abi` | 16 |

Thus **12/101 canonical verifier admissions took part**, all twelve exercised,
with **334 compiled calls** in this command window. The canonical compilation
and standalone verifier metric stays **260/999 and 101/999** (**+0/+0**).
Previously the route had only been measured on an older 1,021-function image;
its 13-provider result is not comparable to this image. The remaining 89
admissions are not claimed as composed. Earlier direct-entry attempts for
`irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` stopped at BPF codegen;
their raw diagnostics are under
`results/r-canonical-route-20261003/build-failures/`.
Arena compat isolation is not verification.

The first real-argument `__accumulate_pelt_segments` entry retained a
constant table as a BPF map relocation and failed stock admission. `entry.py`
now optionally runs the existing generic `ebpfos-lower-const-tables` compiler
pass before BPF codegen. It compiles the unchanged source lookup into a
bounded selection over the same table values. The one-provider KVM trial then
admitted and executed 22 calls; in the ten-provider window it executed 24.
This moves canonical-set composed participation from **9 to 10**, adding one
exercised function. The earlier nine-provider window had 176 calls and is
not directly comparable to the new 199-call window. Raw:
`results/r-canonical-route-20261003/{one-closure,const-table-one,nine-strict,ten-const}/`.

The real-argument compiler can also run the existing generic
`u-machine-imports` pass on each split source unit before it constructs the
entry. It converts matched x86 per-CPU reads to helper 154 on BTF per-CPU
symbols; the stock verifier still checks the resulting access. This moved
`irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` past BPF codegen and stock
admission, from **10 to 12** composed providers. All twelve were exercised in
the same four-vCPU guest with native-identical BusyBox output. The 334 calls
in this window include 3 and 117 calls to the two added functions. The
earlier 199-call window is timing-sensitive and is not a call-count baseline.
Raw: `results/r-canonical-route-20261003/twelve-integrated/console.log`.

## Narrow scalar copy-in route

The next image rebuild used Clang and changed only the generic L1 route and
BTF-generated stubs; all 93 saved function signatures matched its BTF. Its
bzImage SHA-256 is `1515a459c0f77f0e6e9c3b86e2b11a3e8579abe8e717ef0b2fd564b8fc7bca40`.
`output_contract.py` recognized the direct `u32 *` read/write argument in
`is_valid_gup_args`. The generated entry copies its typed native value to a
BPF stack scalar, calls the unchanged source body, then stages the result.
L1 skips an unchanged write and falls back to native if that native scalar
changed during the call. The source has no other store or external effect,
so retry is safe. The stock verifier admitted the provider.

The same BusyBox command in a real four-vCPU, 3-GiB KVM guest produced
identical native and substituted output. All 19 selected providers were
admitted; 18 received compiled calls. `is_mergeable_anon_vma` had zero calls
in this command window. There were **509 compiled calls**, zero fallbacks,
zero trace drops/overruns, and `first_divergence=-1`. Raw:
`results/r-canonical-route-20261003/nineteen-inout-guard/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 28 |
| `__x64_sys_rseq` | 7 |
| `arch_cpu_idle_exit` | 60 |
| `calc_wheel_index` | 5 |
| `can_vma_merge_left` | 52 |
| `can_vma_merge_right` | 31 |
| `choose_idle_cpu` | 22 |
| `d_op_flags` | 10 |
| `exact_match` | 1 |
| `inode_just_drop` | 11 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 21 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 129 |
| `rw_verify_area` | 60 |
| `set_normalized_timespec64` | 16 |
| `sigaction_compat_abi` | 16 |
| `tracefs_d_revalidate` | 18 |

This moves composed admission **18 to 19 of the 101 canonical admissions**
and live exercise **17 to 18**. Call totals vary with scheduling between
guest runs. The latest full-set compilation and standalone verifier census
remains **260/999 and 101/999** (**+0/+0**); this route change did not rerun
that census. The other 82 admissions are not claimed as composed.

## Fixed word-array copy-in route

The next generated route adds typed per-word accessors for source-checked
16–32-byte arrays. The `fast_mix` source reads and writes four 64-bit words
at constant offsets with no other stores or effectful calls. Its unchanged
body runs on a BPF stack copy; L1 stages all four words and checks the native
snapshot before commit. The stock verifier admitted the new provider. All
93 saved signatures still matched the route image's BTF. The four-vCPU,
3-GiB image SHA-256 is
`3be3d0c80838e81856fc398a1beb302064e99574aff746ec335079cfe402e9e6`.

The real BusyBox guest produced `EBPFOS\nhello from the initramfs\n` on
both native and substituted paths, with `first_divergence=-1`. All 20
selected providers admitted; 18 received compiled calls in this command
window. There were **450 compiled calls**, zero native fallbacks and zero
trace drops or overruns. `fast_mix` executed two compiled calls. Raw:
`results/r-word-array-route-20261003/twenty-exercised/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 30 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 55 |
| `calc_wheel_index` | 6 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 21 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 2 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 1 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 153 |
| `rw_verify_area` | 53 |
| `set_normalized_timespec64` | 6 |
| `sigaction_compat_abi` | 13 |
| `tracefs_d_revalidate` | 18 |

Composed admission moves **19 to 20 of 101** canonical verifier admissions;
live exercise stays at **18** in this command window. Call totals vary with
guest scheduling. The frozen route cohort's 999-function census was **260 BPF
objects and 101 stock-verifier admissions**; this route-only change adds
**+0/+0** to that census and did not rerun it. Newer compiler rounds are
tracked in `experiments/m2-busybox-set/STATUS.md`. The other 81 admissions
are not claimed as composed.

## Source-checked void pointer refinement

The next generic scanner found that the read-only `void *` argument of
`should_flush_tlb` is used solely as `struct flush_tlb_info *` in its source
IR. The matching image has one BTF struct of that name. The generated kfunc
accessor uses the concrete type while the native stub retains its `void *`
signature. The stock verifier admitted the provider and it executed through
L1. All 93 saved function signatures matched the rebuilt image's BTF; its
bzImage SHA-256 is
`817e84fa01931ce5ffe7ccd1d45e68568172fd04cca3cb4711f801de4b7c328b`.

The four-vCPU, 3-GiB KVM guest produced `EBPFOS\nhello from the initramfs\n`
on both native and substituted paths, with `first_divergence=-1`. All 21
selected providers admitted, 19 received compiled calls, and there were
**398 compiled calls**, zero fallbacks, and zero trace drops or overruns.
`should_flush_tlb` contributed two compiled calls. Raw:
`results/r-void-refinement-20261003/twentyone/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 14 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 54 |
| `calc_wheel_index` | 5 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 20 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 2 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 117 |
| `rw_verify_area` | 53 |
| `set_normalized_timespec64` | 6 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 13 |
| `tracefs_d_revalidate` | 18 |

The route moves from **20 to 21 of 101** verified functions admitted and
from **18 to 19** exercised in this command window. The 398-call total is
timing-sensitive and is not comparable with the prior 450-call window.
The frozen route cohort's 999-function census stays **260 BPF compiled and
101 stock-verifier admitted** (**+0/+0** from this route-only step). The
other 80 admissions are not claimed as composed.

## Source-checked scalar field writeback

A generic source scanner now recognizes one byte-aligned scalar store to a
field of a BTF-typed, `nocapture` pointer argument when the body has no other
store or effectful call. The generated provider stages the value through an
invocation-scoped kfunc. L1 writes the BTF field only after successful
dispatch; failed calls return to the native function without a partial field
write. The source arithmetic and its other field reads remain in the compiled
body. Of the 93 matching-image BTF-routable source functions scanned,
`bprm_stack_limits` is the one this rule recognizes (field offset 16, size 8).
Its provider passed the stock verifier and executed four compiled calls.

The four-vCPU, 3-GiB KVM guest produced `EBPFOS\nhello from the initramfs\n`
on both native and substituted paths, with `first_divergence=-1`. All 22
selected providers admitted; 20 received compiled calls, totalling **399**,
with zero native fallbacks and zero trace drops or overruns. The image SHA-256
is `69d6d8fcf3ec0cc507ccf2fb085787612005d8db1f8f559a78876470fed07688`.
Raw: `results/r-field-writeback-20261003/twentytwo/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 18 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 50 |
| `bprm_stack_limits` | 4 |
| `calc_wheel_index` | 6 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 19 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 1 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 114 |
| `rw_verify_area` | 54 |
| `set_normalized_timespec64` | 6 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 13 |
| `tracefs_d_revalidate` | 18 |

Composed admission moves **21 to 22 of 101** canonical stock-verifier
admissions, and live exercise moves **19 to 20** in this command window.
Call totals vary with guest scheduling. The full 999-function census stays
**260 BPF compiled / 101 stock-verifier admitted** (**+0/+0** from this
route-only step); it was not rerun. The other 79 admissions are not claimed
as composed.

## Repeated writes to one typed field

The field-effect scanner now accepts multiple conditional stores to one
BTF-checked scalar field, provided the source does not read that field after
a store. It accepts a nonescaping pointer even without a `nocapture` source
attribute. Duplicate BTF struct records must agree on the field's name,
offset, width, and enclosing size. The generated compiler lowering stages
each source store in order; L1 commits the final staged value only after
successful dispatch. `d_flags_for_inode` has two conditional 16-bit stores
to the same `struct inode` field and no other write. It passed the stock
verifier and ran six compiled calls. The 93-image-source scan recognizes
`bprm_stack_limits`, `d_flags_for_inode`, and `count_mounts`; the latter
still has a separate global-data relocation failure and was not selected.
Scan output: `results/r-repeat-field-writeback-20261003/field-contract-scan.txt`.

In real four-vCPU, 3-GiB KVM, native and substituted BusyBox both produced
`EBPFOS\nhello from the initramfs\n`; `first_divergence=-1`. All 23
selected providers admitted, 21 were exercised, and there were **637
compiled calls**, zero native fallbacks, and zero trace drops or overruns.
The image SHA-256 is
`5c7738168d2db3246c1ee6abd3df7512e35cd4590b0130333180ec720dd50d13`.
Raw: `results/r-repeat-field-writeback-20261003/twentythree/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 26 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 61 |
| `bprm_stack_limits` | 4 |
| `calc_wheel_index` | 10 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 23 |
| `d_flags_for_inode` | 6 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 56 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 1 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 264 |
| `rw_verify_area` | 55 |
| `set_normalized_timespec64` | 6 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 13 |
| `tracefs_d_revalidate` | 18 |

Composed admission moves **22 to 23 of 101** canonical stock-verifier
admissions, and live exercise moves **20 to 21** in this command window.
`d_flags_for_inode` contributed six calls. The 637-call total is sensitive
to guest scheduling and is not a controlled delta against the prior
399-call window. The frozen full-set census stays **260 BPF compiled /
101 stock-verifier admitted** (**+0/+0** from this route-only step); it was
not rerun. The other 78 admissions are not claimed as composed.

## Empty compiler barriers in typed field providers

The field scanner accepts an empty inline-assembly template with a memory
clobber, which is a compiler barrier with no native instruction. The barrier
remains in the original source IR. Executable assembly and other effectful
calls still disqualify a field contract. This admits the source-derived
`struct file` field write in `shmem_file_open`; its field location and
4-byte width came from BTF. It passed the guest's stock verifier and ran
10 compiled calls with zero fallbacks.

The real 4-vCPU, 3-GiB KVM run used the tmpfs BusyBox command in
`results/r-empty-barrier-20261004/twentyfour-acpi/console.log`. Native and
substituted output were both `EBPFOS\nhello from the initramfs\nSHMEM\n`;
`first_divergence=-1`. All 24 selected providers admitted, 22 were exercised,
and they made **816 compiled calls**, with zero native fallbacks and zero trace
drops or overruns. The image SHA-256 was
`10fea967be96e01774db37efdc4e3608b34dfff3e68118c15389a9ecbbff45d1`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 32 |
| `__x64_sys_rseq` | 7 |
| `arch_cpu_idle_exit` | 76 |
| `bprm_stack_limits` | 7 |
| `calc_wheel_index` | 7 |
| `can_vma_merge_left` | 51 |
| `can_vma_merge_right` | 30 |
| `choose_idle_cpu` | 26 |
| `d_flags_for_inode` | 14 |
| `d_op_flags` | 10 |
| `exact_match` | 0 |
| `fast_mix` | 80 |
| `inode_just_drop` | 10 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 21 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 300 |
| `rw_verify_area` | 65 |
| `set_normalized_timespec64` | 12 |
| `shmem_file_open` | 10 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 16 |
| `tracefs_d_revalidate` | 18 |

This is one more selected provider and one more exercised provider than the
previous 23-provider route run. Total calls are scheduling and command-window
dependent, so the 816 versus 637 total is not a controlled delta. This route
image used `CONFIG_LTO_NONE=y` and ACPI, while the provider source units were
split from the earlier canonical LTO image. All 93 saved selected-function
BTF signatures matched this image, and native `mm/shmem.c` was unchanged, but
this does **not** establish a matching-image LTO result. The frozen full-set
census remains **260/999 compiled, 101/999 stock-verifier admitted**
(**+0/+0** from this route-only step); it was not rerun. The remaining 77
verified functions are not claimed as composed.

## Single-integer by-value BTF wrappers

The BTF stub generator now flattens only a by-value struct whose one integer
member starts at offset zero and fills the entire 1-, 2-, 4-, or 8-byte
record. The linked LLVM prototypes of `in_group_p` and
`mprotect_folio_pte_batch` respectively take `i32` and `i64` for those
arguments. On this route image, BTF eligibility for the 101 stock-verified
names increased **95 to 97**; the earlier canonical LTO route image had
93 eligible names. The generated 95-stub kernel image built with SHA-256
`ab6ef71ecf692ce99e1d17edc436859e5b44048b9ba3d244f28260d9741b7ce6`.

Two real four-vCPU KVM trials did not admit either new provider. The
`mprotect_folio_pte_batch` object compiled but load failed because its
`.data..ro_after_init` BPF map was not created. `in_group_p` compiled after
the existing generic x86 lowering pass handled its per-CPU read, but the
stock verifier rejected an RCU nullable `cred` dereference. Raw logs:
`results/r-byval-scalar-20261004/{twentyfive,twentyfive-in-group}/console.log`.
The latter trial selected 25 providers, admitted 24, exercised 22, and made
893 compiled calls with zero fallbacks. Native and substituted BusyBox output
matched (`first_divergence=-1`), but the **25-provider oracle failed** on
incomplete admission (`COMPOSED_GUEST_EXIT 1`). The new provider contributed
zero compiled calls.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 38 |
| `__x64_sys_rseq` | 8 |
| `arch_cpu_idle_exit` | 82 |
| `bprm_stack_limits` | 8 |
| `calc_wheel_index` | 11 |
| `can_vma_merge_left` | 58 |
| `can_vma_merge_right` | 34 |
| `choose_idle_cpu` | 31 |
| `d_flags_for_inode` | 16 |
| `d_op_flags` | 12 |
| `exact_match` | 0 |
| `fast_mix` | 84 |
| `in_group_p` | 0, admission rejected |
| `inode_just_drop` | 12 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 24 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 321 |
| `rw_verify_area` | 70 |
| `set_normalized_timespec64` | 14 |
| `shmem_file_open` | 11 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 17 |
| `tracefs_d_revalidate` | 18 |

Measured composed participation stayed **24/101 admitted and 22 exercised**
(**+0/+0**); the full frozen census stayed **260/999 compiled and 101/999
stock verified** (**+0/+0**). Total calls are scheduling and command-window
dependent. This diagnostic kernel was non-LTO while provider source units
came from the prior LTO image, so it is not a matching-image LTO result.

## Two-register aggregate arguments and results

The BTF ABI generator now accepts a 16-byte struct with exactly two 64-bit
integer fields at offsets zero and eight. Its argument words occupy separate
x86-64 registers. A returned pair uses a stub-local temporary in frame word
10; the existing L1 writeback route stages both words and copies them only
after successful dispatch. The BPF entry calls the original source body,
inlined by LLVM because the BPF backend cannot emit aggregate subprogram
returns. The generic x86 pass lowered the source's signed remainder into
ordinary unsigned arithmetic before BPF codegen. No verifier budget or
kernel source behavior changed.

`timestamp_truncate` compiled, passed the guest's stock verifier, and made
**95 compiled calls**. In a real four-vCPU, 3-GiB KVM guest, all **25**
selected providers admitted and **23** were exercised; they made **682**
compiled calls, with zero native fallbacks and trace drops/overruns. Native
and substituted BusyBox output matched exactly, `first_divergence=-1`, and
`COMPOSED_GUEST_EXIT 0`. Raw:
`results/r-pair-result-20261004/twentyfive/console.log`. Image SHA-256:
`48c1ad14c63425a9b955b22a653733802a7d52a830d831d52143714eb2739326`.
All 96 generated stub signatures matched the final image BTF. The 101-name
cohort's BTF ABI eligibility on this diagnostic image moved **97 to 99**.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 34 |
| `__x64_sys_rseq` | 8 |
| `arch_cpu_idle_exit` | 67 |
| `bprm_stack_limits` | 8 |
| `calc_wheel_index` | 7 |
| `can_vma_merge_left` | 58 |
| `can_vma_merge_right` | 34 |
| `choose_idle_cpu` | 25 |
| `d_flags_for_inode` | 16 |
| `d_op_flags` | 12 |
| `exact_match` | 0 |
| `fast_mix` | 2 |
| `inode_just_drop` | 12 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 24 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 126 |
| `rw_verify_area` | 70 |
| `set_normalized_timespec64` | 14 |
| `shmem_file_open` | 11 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 17 |
| `timestamp_truncate` | 95 |
| `tracefs_d_revalidate` | 18 |

Composed admission moved **24 to 25 of 101** and live exercise **22 to 23**.
The 682-call total is workload and scheduling dependent and is not a
controlled delta from the previous 893-call failed trial. The latest complete
standard-driver census remains **260/999 compiled and 101/999 verified**
(**+0/+0** from this route-only change); workstream I's separate compiler
configuration reports **276/999 and 109/999** and has not been composed with
these stubs. This image is non-LTO with provider IR from an earlier LTO image,
so it is not a strict matching-image LTO result. The remaining 76 verified
functions are not claimed as composed.

## Six-argument entry and boolean return lowering

The generic entry linker now inlines source bodies whose calls need more than
five BPF argument registers, and uses the source LLVM return width when BTF
describes a narrower C boolean as an integer. The P x86 pass lowered three
signed divisions in `__zone_watermark_ok`, allowing it to compile to BPF.
This is a code-generation result only: the stock verifier rejected that
provider's unbounded trusted-pointer offset.

Three 26-provider KVM attempts had different new-provider blockers:
`avg_vruntime` wrote to a read-only `cfs_rq` pointer
(`results/r-avg-vruntime-20261004/twentysix/console.log`);
`__zone_watermark_ok` computed an unbounded trusted-pointer offset
(`results/r-zone-watermark-20261004/twentysix/console.log`);
`pid_child_should_wake` used an invalid variable offset into
`signal_struct` (`results/r-pid-child-20261004/twentysix/console.log`).
The candidate sequence stopped at the third blocker. None of these three
was admitted, so none contributes compiled calls.

The rebuilt `timestamp_truncate` provider, using the changed entry linker,
passed with the established 25-provider set in a real four-vCPU, 3-GiB KVM
guest. All **25/25** providers admitted, **23** were exercised, and they made
**833** compiled calls with zero native fallbacks. BusyBox native and
compiled output matched byte for byte: `first_divergence=-1`,
`COMPOSED_GUEST_EXIT 0`; output included EBPFOS, the initramfs hello,
SHMEM, and the `ls -l /hello` line. All trace reports had zero dropped and
overrun events. Raw:
`results/r-entry-inline-20261004/final25/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 57 |
| `__x64_sys_rseq` | 8 |
| `arch_cpu_idle_exit` | 86 |
| `bprm_stack_limits` | 8 |
| `calc_wheel_index` | 8 |
| `can_vma_merge_left` | 58 |
| `can_vma_merge_right` | 34 |
| `choose_idle_cpu` | 27 |
| `d_flags_for_inode` | 16 |
| `d_op_flags` | 12 |
| `exact_match` | 0 |
| `fast_mix` | 7 |
| `inode_just_drop` | 12 |
| `irq_fpu_usable` | 3 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 24 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 222 |
| `rw_verify_area` | 71 |
| `set_normalized_timespec64` | 14 |
| `shmem_file_open` | 11 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 17 |
| `timestamp_truncate` | 98 |
| `tracefs_d_revalidate` | 18 |

The measured route count remains **25/101 admitted and 23 exercised**
(**+0/+0** this step). The latest full standard-driver set remains
**260/999 compiled and 101/999 stock verified** (**+0/+0** this step).
This route image is non-LTO with provider IR from an earlier LTO image,
so it does not establish a matching-image LTO result.

## Source boolean argument ABI

The BTF-generated stub carries a C boolean in its native 8-bit argument
register, while LLVM represents the source parameter as `i1`. The entry
linker now uses the source parameter type and truncates that register at
the call. It rejects every other observed BTF/source parameter disagreement,
including an LTO-specialized scalar parameter where BTF expects a pointer.
This check prevents a silently mismatched provider call.

`can_vma_merge_right` and `is_mergeable_anon_vma` were rebuilt with this
generic rule. In a real four-vCPU, 3-GiB KVM run, **25/25** providers admitted
and **23** were exercised, with **981** compiled calls and zero fallbacks.
`can_vma_merge_right` made **34** compiled calls;
`is_mergeable_anon_vma` made **0**. Native and compiled BusyBox output was
byte-identical (`first_divergence=-1`, `COMPOSED_GUEST_EXIT 0`); all
trace-buffer reports had zero drops and overruns. Raw:
`results/r-bool-arg-20261004/both25/console.log`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 38 |
| `__x64_sys_rseq` | 8 |
| `arch_cpu_idle_exit` | 81 |
| `bprm_stack_limits` | 8 |
| `calc_wheel_index` | 13 |
| `can_vma_merge_left` | 58 |
| `can_vma_merge_right` | 34 |
| `choose_idle_cpu` | 34 |
| `d_flags_for_inode` | 16 |
| `d_op_flags` | 12 |
| `exact_match` | 0 |
| `fast_mix` | 86 |
| `inode_just_drop` | 12 |
| `irq_fpu_usable` | 3 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 24 |
| `kernfs_active` | 20 |
| `rcu_is_cpu_rrupt_from_idle` | 306 |
| `rw_verify_area` | 71 |
| `set_normalized_timespec64` | 14 |
| `shmem_file_open` | 11 |
| `should_flush_tlb` | 2 |
| `sigaction_compat_abi` | 17 |
| `timestamp_truncate` | 95 |
| `tracefs_d_revalidate` | 18 |

The measured route count remains **25/101 admitted and 23 exercised**
(**+0/+0** this step); total calls vary with scheduling and workload.
The cited full standard-driver set remains **260/999 compiled and 101/999
stock verified** (**+0/+0** from this route change). This diagnostic image
is non-LTO with provider IR from an earlier LTO image.

New candidate failures were recorded without workarounds:
`fault_in_kernel_space` retained one unmapped alternative-assembly site
before BPF codegen; `exact_lock` reached the verifier with an untyped
`void *` scalar; `native_send_call_func_single_ipi` had no BTF for its
static-call target. Raw guest logs:
`results/r-exact-lock-20261004/twentysix/console.log` and
`results/r-send-call-ipi-20261004/twentysix/console.log`.

## Canonical 1,031-function cohort, 2026-10-04

M2's complete standard closure census on pinned Linux `f696333e3` compiled
265/1,031 and passed the stock verifier for **101/1,031** BusyBox-executed
functions (`results/m2-canonical-f696-20261004/standard-b691/btf-merged/`).
`select_verified.py` joined that complete census to the pinned BTF and found
**97/101 route-representable ABIs**. Four verified functions lack a BTF
signature this route can represent: `count`, `crng_fast_key_erasure`,
`entity_lag`, and `sane_fdtable_size`. Tagged pointer support raises whole-set
BTF ABI eligibility from 974 to 1,002 of 1,031, but no currently verified
function has a tagged pointer argument, so that rule adds zero to this run.

The route built **76/97** real-argument provider objects from the exact
canonical linked IR. The remaining 21 stopped in route compilation or source
effect-contract validation. The first four-vCPU guest tried all 76 together:
22 loaded and enabled; 54 had a recorded load or route rejection. Its native
and composed BusyBox outputs matched, but the runner correctly returned failure
for incomplete admission (`results/r-f696-composed-20261004/diagnostic76/`).
A second four-vCPU, 3-GiB guest ran all 22 admitted objects together on the
canonical command `busybox sh -c 'echo EBPFOS | cat; cat /hello'` and passed:
**22/22 substituted, 18 exercised, 458 compiled calls, 19 native fallbacks,
first output divergence -1, guest exit 0**. Both outputs were exactly
`EBPFOS\nhello from the initramfs\n`. Raw console and image hash:
`results/r-f696-composed-20261004/final22/`.

| Compiled function | Calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 20 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 59 | 0 |
| `calc_wheel_index` | 4 | 0 |
| `can_vma_merge_left` | 30 | 0 |
| `can_vma_merge_right` | 18 | 0 |
| `choose_idle_cpu` | 17 | 0 |
| `d_op_flags` | 4 | 0 |
| `exact_match` | 0 | 0 |
| `fast_mix` | 2 | 0 |
| `inode_just_drop` | 4 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `is_mergeable_anon_vma` | 0 | 0 |
| `is_valid_gup_args` | 0 | 12 |
| `kernfs_active` | 20 | 0 |
| `ksoftirqd_should_run` | 0 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 138 | 0 |
| `rw_verify_area` | 47 | 7 |
| `set_normalized_timespec64` | 6 | 0 |
| `sigaction_compat_abi` | 13 | 0 |
| `timestamp_truncate` | 53 | 0 |
| `tracefs_d_revalidate` | 18 | 0 |

The route image is rebuilt from the pinned `f696333e3` source and the
byte-identical canonical config with 97 BTF-generated stubs. All 97 saved
provider ABI signatures match its BTF. Its SHA-256 is
`8f8837d9a4ca2292547962beb502f3a3de8f5b38a7c08cefdc9793363a9e849d`,
which differs from the unstubbed canonical image; therefore this is an
exact-source/IR route experiment, not a byte-identical-image rerun of M2's
verifier census. Every provider in the final result passed the route image's
stock verifier. The 999-function cohort's 25/23 result used another image and
workload and is not a comparable baseline. This step establishes **22**
composed functions on the 1,031-function cohort; the whole-set compile and
verifier counts remain 265/101 (+0/+0). Arena compat isolates components;
it is not a verification mechanism.

## Per-function cut on the pinned 1,031-function cohort

U's matching-image cut census compiled **855/1,031** functions and admitted
**140/1,031** with the stock verifier, compared with 265/95 for its whole
closure baseline (`results/u-closure-20261004/canonical-cut/`). This route
joined all 140 admitted names to the pinned image's BTF: 138 have a supported
ABI, including one-register pointer unions and pointer wrappers. The other
two, `entity_lag` and `slab_alloc_node`, have no BTF `FUNC`. The route
compiler built 110 real-argument objects from the matching linked IR and
per-function cut units. This is an additional route compile step, separate
from U's 855-object census.

The first generated image had 138 stubs and 213 argument kfunc IDs. The
guest reported `R_ARG_KFUNC_INIT rc=-7 count=213`; no verifier permission was
changed. Regenerating from the 110 successfully built objects gives 166 IDs,
within the stock kernel's existing registration limit. A four-vCPU diagnostic
guest attempted all 110 together: 23 loaded and enabled, 21 received compiled
calls, and the BusyBox outputs matched. The runner returned failure for the
87 incomplete admissions as intended. Its 900-call count is specific to that
timing window. Raw: `results/r-f696-cut-route-20261004/diagnostic110/`.

The final four-vCPU, 3-GiB KVM guest ran all 23 admitted cut-route objects
together on `busybox sh -c 'echo EBPFOS | cat; cat /hello'`. It passed with
**23 substituted, 20 exercised, 369 compiled calls, 19 whole-function native
fallbacks, zero native-import calls, and byte-identical output**
(`first_divergence=-1`, `COMPOSED_GUEST_EXIT 0`). Both outputs were
`EBPFOS\nhello from the initramfs\n`. Counts vary with guest scheduling.
Raw console and image hash: `results/r-f696-cut-route-20261004/final23/`.

| Compiled function | Calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 17 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 45 | 0 |
| `bprm_stack_limits` | 4 | 0 |
| `calc_wheel_index` | 4 | 0 |
| `choose_idle_cpu` | 16 | 0 |
| `d_flags_for_inode` | 6 | 0 |
| `d_op_flags` | 4 | 0 |
| `exact_match` | 0 | 0 |
| `fast_mix` | 2 | 0 |
| `inode_just_drop` | 4 | 0 |
| `irq_fpu_usable` | 2 | 0 |
| `is_mergeable_anon_vma` | 4 | 0 |
| `is_valid_gup_args` | 0 | 12 |
| `kernfs_active` | 20 | 0 |
| `ksoftirqd_should_run` | 0 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 96 | 0 |
| `rw_verify_area` | 47 | 7 |
| `set_normalized_timespec64` | 6 | 0 |
| `shmem_file_open` | 5 | 0 |
| `sigaction_compat_abi` | 13 | 0 |
| `timestamp_truncate` | 52 | 0 |
| `tracefs_d_revalidate` | 18 | 0 |

The route image uses pinned `f696333e3` source/config and the same linked IR
as the census, with generated stubs. Its SHA-256 is
`f5afd4361a1c7c68bac661e9838523f8d316b8595fc7bcb11181aa77c526a1bb`;
it is not byte-identical to U's unstubbed census image. All 23 passed the
stock verifier on this route image. Relative to this cohort's previous
composed run, participation rose **22 to 23**. The U cut itself moved the
separately measured source compilation and stock admission metrics **265 to
855** and **95 to 140**; the route code here did not change those counts.
The remaining 87 built route objects failed admission or loading in the
diagnostic; examples include pointer-type errors, unavailable native-import
kfuncs, and missing global-data maps. They are not counted as composed.
Arena compatibility provides isolation, not verification.

## Provider-expanded cut, 2026-10-04

U's latest completed selected cut census compiled **867/1,031** and passed
the stock verifier for **167/1,031** functions. Round5 has the same 167
admitted names as round4. Both use the pinned `f696333e3` image and linked
IR as the first cut. Relative to the first cut, compilation moved 855 to
867 (+12) and stock admission moved 140 to 167 (+27). These are U's census
gains, not changes caused by the route. Raw selection:
`results/u-closure-20261004/selected-round5/`.

The route selector found 164/167 BTF-representable signatures. It found 129
real-argument route objects, including 19 newly built from the same pinned
linked IR. Six new objects were rebuilt with U's admitted callee definitions
bound into their per-function units; this preserved the source call graph
and removed unresolved native-call sites. The generated route image has 129
stubs, 195 argument accessor IDs, and matching BTF signatures for all 129.
Its SHA-256 is
`569d3ebf972907c6c9b2b01a45779693a98ba06a6e17e891efed5bd9ec2b422a`.
Generated stubs change the image hash from the unstubbed census image.

The four-vCPU diagnostic tried all 129 objects together. The stock guest
enabled 25, including newly admitted `can_vma_merge_left` and
`can_vma_merge_right`; 104 failed loading or admission. The runner returned
failure for this incomplete selection. Raw:
`results/r-f696-cut-route-20261004/round4-provider-diagnostic129/`.
The final four-vCPU, 3-GiB KVM guest ran all 25 enabled objects together:
**25 composed, 21 exercised, 710 compiled calls, 19 native fallbacks, zero
native-import calls**, and byte-identical BusyBox output
(`first_divergence=-1`, `COMPOSED_GUEST_EXIT 0`). Both outputs were
`EBPFOS\nhello from the initramfs\n`. Raw:
`results/r-f696-cut-route-20261004/round4-final25/`.

| Compiled function | Calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 21 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 64 | 0 |
| `bprm_stack_limits` | 4 | 0 |
| `calc_wheel_index` | 11 | 0 |
| `can_vma_merge_left` | 30 | 0 |
| `can_vma_merge_right` | 18 | 0 |
| `choose_idle_cpu` | 26 | 0 |
| `d_flags_for_inode` | 6 | 0 |
| `d_op_flags` | 4 | 0 |
| `exact_match` | 0 | 0 |
| `fast_mix` | 56 | 0 |
| `inode_just_drop` | 4 | 0 |
| `irq_fpu_usable` | 2 | 0 |
| `is_mergeable_anon_vma` | 0 | 0 |
| `is_valid_gup_args` | 0 | 12 |
| `kernfs_active` | 20 | 0 |
| `ksoftirqd_should_run` | 0 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 297 | 0 |
| `rw_verify_area` | 49 | 7 |
| `set_normalized_timespec64` | 6 | 0 |
| `shmem_file_open` | 5 | 0 |
| `sigaction_compat_abi` | 13 | 0 |
| `timestamp_truncate` | 52 | 0 |
| `tracefs_d_revalidate` | 18 | 0 |

On the same cohort, composed participation moved **23 to 25 (+2)**. Call
totals vary with guest scheduling. The two new functions contributed 48
compiled calls in this window. The route image uses the stock verifier;
arena compatibility provides isolation, not verification.

## Matching libbpf global-data probe

The composed runner now links the same syscall-probe libbpf archive as U's
cut verifier loader. The pinned guest has `CONFIG_NET=n`, so libbpf's usual
socket-filter probe falsely reports that global-data maps are unsupported.
With system libbpf, a 129-object diagnostic selected 25 and rejected global
data references as maps that were never created. With the matching libbpf,
those objects reached the stock verifier; for example `copy_fs_struct`
advanced from a missing `.bss` map to the denied native
`kmem_cache_alloc_noprof` call. The full 129-object diagnostic still enabled
25. Raw: `results/r-f696-cut-route-20261004/round5-static-diagnostic129/`.

A provider-expanded trial rebuilt the 27 newly admitted roots against the
current 167-admitted callee set. Seven new variants plus the existing 25 were
tried together, but none of the seven passed the route image's stock verifier.
Raw: `results/r-f696-cut-route-20261004/round5-provider-all-diagnostic/`.
The final 25-provider four-vCPU KVM rerun passed with **25 composed, 21
exercised, 778 compiled calls, 19 native fallbacks, zero native-import calls**
and byte-identical BusyBox output (`first_divergence=-1`, guest exit 0).
The libbpf archive SHA-256 is
`358c6193ad6fa84466e9c19fe7032622d2e9cdd5dd1d7047b39f36a5d144f0c5`.
Raw: `results/r-f696-cut-route-20261004/round5-static-final25/`.

| Compiled function | Calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 22 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 71 | 0 |
| `bprm_stack_limits` | 4 | 0 |
| `calc_wheel_index` | 13 | 0 |
| `can_vma_merge_left` | 30 | 0 |
| `can_vma_merge_right` | 18 | 0 |
| `choose_idle_cpu` | 26 | 0 |
| `d_flags_for_inode` | 6 | 0 |
| `d_op_flags` | 4 | 0 |
| `exact_match` | 0 | 0 |
| `fast_mix` | 76 | 0 |
| `inode_just_drop` | 4 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `is_mergeable_anon_vma` | 0 | 0 |
| `is_valid_gup_args` | 0 | 12 |
| `kernfs_active` | 20 | 0 |
| `ksoftirqd_should_run` | 0 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 336 | 0 |
| `rw_verify_area` | 49 | 7 |
| `set_normalized_timespec64` | 6 | 0 |
| `shmem_file_open` | 5 | 0 |
| `sigaction_compat_abi` | 13 | 0 |
| `timestamp_truncate` | 52 | 0 |
| `tracefs_d_revalidate` | 18 | 0 |

The three diagnostic blockers in order were skipped global-data maps,
stock-verifier pointer or denied-import errors after the loader correction,
and route codegen or verifier errors in the expanded-provider variants.
No verifier settings changed. The latest pinned selected cut remains
**867 compiled / 167 admitted**; this loader correction changed neither
count, and composed participation remains **25 (+0)**. The call count differs
from the earlier 710-call window because guest scheduling varies.

## Combined cut variants and route capacity, 2026-10-04

The newest per-root selection across U and V has **868 compiled / 196
stock-verifier-admitted** functions on the same pinned 1,031-function cohort
(`results/v-cut-denied-fallback-20261004/combined-u-v/`). This is +1 compiled
and +29 admitted relative to U round5; those gains came from the compiler
and verifier experiments, not this route. The BTF selector supports 192/196
signatures. Matching linked-IR route compilation produced 141 candidate
objects, including twelve from V's newly admitted roots; another seventeen
new roots failed route code generation.

The first Clang-built, four-vCPU diagnostic tried the prior 25 providers
together with those twelve new objects. All 25 prior providers loaded;
none of the twelve new ones did. Their failures included stock-verifier
pointer and write checks, unavailable BTF externs and tracepoint relocation.
The incomplete trial exited 1; its raw log is
`results/r-uv-composed-20261004/diagnostic37-llvm/`.

The generated route has a separate registration constraint. For 141 candidate
objects, `prune_unused_route_kfuncs.py` removed unused generated accessors
from the kernel registration table, reducing it from 217 to 209 entries.
It changes no BPF object or verifier rule. This still exceeds the space left
under the stock 256-entry per-hook kfunc limit once the other registered
sets are included. The guest denied typed accessor calls and enabled only
eight pointer-free providers. Its 1,369 compiled calls and byte-identical
BusyBox output are diagnostic only: the incomplete selection exited 1, so
141 is not a composed count. Raw:
`results/r-uv-composed-20261004/diagnostic141/`.

The complete 25-provider route was rerun with Clang/LLD 18.1.3 on the same
pinned source/config, with four vCPUs and 3 GiB RAM. Its generated-stub image
SHA-256 is
`963ef87b969e0c19c5662034c93ea26f1ec7cea60e6ef1f2250f0a3d1fce7176`.
All **25 composed providers** loaded; **21 were exercised** with **800
compiled calls, 19 native fallbacks and zero native-import calls**. Native
and composed BusyBox output matched byte-for-byte (`first_divergence=-1`),
and the guest exited 0. Raw:
`results/r-uv-composed-20261004/final25-llvm/`. The new combined census
therefore changed the measured composed count by **+0**, leaving 25. Arena
compatibility provides isolation, not verification.

## Shared BTF-typed pointer accessors, 2026-10-04

The current selected per-function cut for the pinned 1,031-function cohort
has **867 BPF objects / 167 stock-verifier admissions**. The route rebuilt
all 129 available real-argument objects from matching linked IR. The
generated argument kfuncs previously numbered 166 for those objects;
`share_route_arg_kfuncs.py` groups an accessor only with others of the
same BTF-derived pointer type and argument slot. Its generated kernel body
asks the existing L1 route/token-checked accessor for each eligible route.
This reduced argument kfuncs to 87, and total generated registrations
from **195 to 116**. Provider BPF uses the corresponding shared names;
pointer accesses remain typed and in place, and the stock verifier remains
unchanged. The helper grouping also passed its type/slot checks and the
existing 25 entry tests.

The rebuilt image uses Clang/LLD 18.1.3, four vCPUs and 3 GiB RAM. Its
SHA-256 is
`d92c360903605e4968f385bfb4bd21d959c8e7f0b9c8467ee8d3ed9fa9aaf0e8`.
The 129-object diagnostic enabled **25** and exited 1 because the other
104 did not all load. Its 1,155 compiled calls and equal output are
diagnostic, not a 129-function composed success. Raw:
`results/r-shared-route-20261004/diagnostic129/`.

The final guest ran exactly those 25 enabled providers together. It
reported **25 composed, 22 exercised, 480 compiled calls, zero native
fallbacks, zero native-import calls**, byte-identical native and composed
BusyBox output (`first_divergence=-1`), and guest exit 0. Raw:
`results/r-shared-route-20261004/final25-selected/`. Call totals vary with
guest scheduling. This route change moves the selected-cut metrics **+0
compiled / +0 admitted / +0 composed**; it reduces the generated typed
accessor count and keeps the existing composed result. Direct BTF-typed
pointer reads remain in place. Pointer outputs that currently use staged
writeback still need a verifier-provable direct write interface as V's type
recovery progresses. Arena compatibility provides isolation, not
verification.
