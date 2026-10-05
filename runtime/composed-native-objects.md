# Typed native aggregate object bindings

The generic LLVM pass `native_objects.cpp` binds externally linked named
struct/union globals through generated typed L1 accessors. Each accessor
returns the live kernel object's address. Original GEPs and loads, including
PHIs joining live objects, remain in source IR and are checked by the stock
verifier. No copied initializer, scalar-to-pointer cast, write grant, verifier
change or budget increase is used. Constant-expression GEP users are expanded;
initializer relocations fail explicitly. Local globals remain component data.

`generate_native_objects.py` consumes the pass's JSON report, the matching
image's BTF and System.map. It rejects absent/local native symbols and differing
aggregate sizes. The native compiler/linker supplies the accessor's real C
return type and object address; no numeric BTF ID or native address is invented.
A small C wrapper preserves the typed extern BTF when linked to opaque LLVM IR.
The regression tests cover changing live fields, object identity, PHIs/GEPs,
invalid bindings, initializer rejection and denied-import source retention.

## Last result before unified-pipeline migration

Pinned 1,031-function cohort, Linux source `f696333e3`, LLVM/Clang 18.1.3.
M2's retained cut selection remains **892 built / 222 stock admitted**
(115 source-bearing, 107 probe-only), not a fresh census in this round.
`vma_wants_writenotify` now reads the live `noop_backing_dev_info` object.
Its denied native import `vma_fs_can_writeback` is retained as the original
compiled source by the existing native-cut option; no Linux body was rewritten.

Four-vCPU, 3-GiB KVM attempted all 183 available real-argument providers:
**31 enabled / 29 exercised / 1,963 compiled calls**, zero native fallbacks
or imports, identical output. Diagnostic exit 1 accounts for 152 unavailable
or rejected objects. The final package passed with **31 composed / 29 exercised /
792 compiled calls**, zero fallbacks/imports, identical BusyBox output,
zero trace drops/overruns and guest exit 0. The new function completed **22**
compiled calls in both runs. This step moves **30 -> 31 composed**; the cited
census counts do not change. Call counts vary with scheduling.

Raw: `results/r-native-object-route-20261005/{matching-all,final}/`;
`final/calls.tsv`, generated code, compiler/build logs and hashes are retained.
The earlier `all/` setup diagnostic was stopped and is not execution evidence.
Reused route image SHA-256:
`2b4f7a8cada6150b3eccea33ad8a100fa5c1d572ff66089d4c6a534e4c83c8f9`.
It differs from the canonical census image; only generated L1 glue was added
and the existing build incrementally relinked. Callback providers were rebuilt
against the new image's address map. Large IR and images remain outside results.

## Build interface

After the whole-LTO route extraction, pass the existing per-root denied-native
import table with `extract_route_units.py --denied-native-targets <id-callee.tsv>`.
Apply the object pass and generate its typed bindings:

```sh
opt -load-pass-plugin=<native-objects.so> \
  -passes=ebpfos-route-native-objects,verify <unit.bc> -o <bound.bc> > <bindings.json>
python3 runtime/generate_native_objects.py \
  --bindings <bindings.json> --vmlinux <matching-vmlinux> \
  --system-map <matching-System.map> --bpftool <bpftool> \
  --kernel-output <object-accessors.c> --bpf-output <object-bindings.c>
clang -target bpf -O2 -g -fshort-wchar -emit-llvm -c <object-bindings.c> -o <bindings.bc>
llvm-link <bound.bc> <bindings.bc> -o <linked-unit.bc>
```

Compile the generated kernel accessors with the L1 stubs and rebuild the reused
image. Give `linked-unit.bc` to the real-entry builder with the same section,
machine, X86, ABI and import passes. Generate callback addresses from that
rebuilt image. This interface is now an input to the unified real-entry
pipeline, replacing separately checked synthetic entries.

U `73a6a693` landed load-time scalar field declarations for syscall components.
This retained route image predates that substrate, and route providers use
RAW_TRACEPOINT: the new write callback currently serves SYSCALL programs.
The staged-output transition therefore needs the matching route program-type
hook plus a per-invocation undo journal before direct stores can preserve
native fallback on a fault. Candidate ownership rows alone do not prove
exclusive ownership or synchronization. No direct-write result is claimed here.

## Final compiled-call counts

| Function | Calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 14 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 57 |
| `bprm_stack_limits` | 4 |
| `calc_wheel_index` | 5 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 17 |
| `copy_from_kernel_nofault_allowed` | 8 |
| `d_flags_for_inode` | 6 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 2 |
| `fault_in_kernel_space` | 229 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `ksoftirqd_should_run` | 2 |
| `mm_free_global_asid` | 5 |
| `rcu_is_cpu_rrupt_from_idle` | 141 |
| `rw_verify_area` | 59 |
| `set_normalized_timespec64` | 6 |
| `shmem_file_open` | 5 |
| `sigaction_compat_abi` | 13 |
| `special_mapping_close` | 18 |
| `timestamp_truncate` | 47 |
| `tracefs_d_revalidate` | 18 |
| `vma_wants_writenotify` | 22 |
| `vruntime_eligible` | 20 |
