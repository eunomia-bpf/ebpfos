# Wide arithmetic in real-argument routes

`entry.py --lower-wide-arithmetic --abi-plugin <plugin>` now runs the existing
`ebpfos-lower-wide-mul-compare` and `ebpfos-lower-wide-mul-shift` LLVM passes
before BPF codegen. The route previously omitted these census passes. No
source function, verifier semantics or limits changed.

On the pinned f696333e3 cohort, the normal native-cut splitter extracted
`vruntime_eligible` (ID 4450) from the canonical linked IR. Machine-import
and x86 lowering preceded its real-argument entry. The control failed BPF
codegen on `__multi3`; enabling the generic pass lowered one comparison and
compiled it. The BTF-generated stub receives `struct cfs_rq *` and `u64`.
Its provider reads the live kernel objects through a typed pointer in place;
it uses no pointer copy-in, writeback or arena rebinding.

The latest published cut census remains **891 compiled / 222 individually
stock-verifier admitted** out of 1,031 canonical BusyBox functions
(`/workspaces/canonical/20261004-f696333e3/selected891/`). BTF stubs cover 221
signatures; `slab_alloc_node` has no BTF FUNC. Available real-argument objects
increased **143 to 144**. A four-vCPU diagnostic tried all 144, admitted 26
and rejected 118; it exited 1 because the selected package was incomplete.
The rejected source bodies are not composed admissions.

The final run selected all 26 admitted route objects in one real four-vCPU,
3-GiB KVM guest. It substituted **26**, exercised **23**, recorded **484
compiled calls**, **zero native fallbacks** and **zero native-import calls**.
`vruntime_eligible` executed **24** compiled calls. BusyBox output was
identical to native (`first_divergence=-1`), tracing had no drops/overruns,
and `COMPOSED_GUEST_EXIT` was 0. Call counts vary with scheduling.

The reused route build retains the pinned source bodies and adds generated
L1 glue; its image differs from the native census image. Route image SHA-256:
`4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
Raw diagnostic, paired compiler logs, 25 passing entry tests, image build and
final guest: `results/r-wide-arithmetic-route-20261004/`.

## Per-provider compiled calls in the final guest

| Function | Calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 18 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 50 |
| `bprm_stack_limits` | 4 |
| `calc_wheel_index` | 5 |
| `can_vma_merge_left` | 30 |
| `can_vma_merge_right` | 18 |
| `choose_idle_cpu` | 19 |
| `d_flags_for_inode` | 6 |
| `d_op_flags` | 4 |
| `exact_match` | 0 |
| `fast_mix` | 2 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 2 |
| `is_mergeable_anon_vma` | 0 |
| `is_valid_gup_args` | 12 |
| `kernfs_active` | 20 |
| `ksoftirqd_should_run` | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 117 |
| `rw_verify_area` | 56 |
| `set_normalized_timespec64` | 6 |
| `shmem_file_open` | 5 |
| `sigaction_compat_abi` | 13 |
| `timestamp_truncate` | 47 |
| `tracefs_d_revalidate` | 18 |
| `vruntime_eligible` | 24 |

The TSC calibration printk splits the `fast_mix` summary at console lines
538-540; its visible suffix reports two calls. The 26 rows sum to the guest's
484-call aggregate.

## Handoff to M2

The reused image is `.build/r-f696-route/build/arch/x86/boot/bzImage`.
The 144 route objects and new source unit remain under
`.build/r-f696-route/normal-entry/`; the final selection is
`results/r-wide-arithmetic-route-20261004/final-selection/admitted-objects/`.
Generate a new selection from the latest cut table, this build's `vmlinux`,
and `normal-entry/objects-144`, with the diagnostic console as `--enabled-log`.
Then pass `admitted-objects/` to `run-composed-kvm.sh`. Use
`normal-entry/signatures-144.json` and `shared-144.json` to regenerate the
new entry against these BTF-generated stubs. The compiled source is `p.bc`;
add `--lower-wide-arithmetic` with `normal-entry/abi.so`.

Measured movement attributable to this route change: **compiled 891 → 891,
admitted 222 → 222, composed 25 → 26**. Standalone cut admission does not
imply real-argument admission. Arena compatibility provides isolation, not
verification. Existing staged pointer outputs remain transitional until a
stock-verifier proof permits direct writes.
