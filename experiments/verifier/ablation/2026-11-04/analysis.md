# E10: matched real-load barrier removal

The fixed sample passes **3 -> 5 -> 8 -> 8 / 250** in A0/A1/A2/A3. A1 adds two diagnostic passes; A2 adds three. **New production verified functions: zero.** All 21 configured paper targets still reject; four targets have no definition in this configuration. Only A0 runs production policy. No A1/A2/A3 result is published as verified or enters the six numbers.

**A3 adds no passes: 8 -> 8 /250 and 0 ->0 /21 configured targets.** It consumes VPOINTER's existing promoted/static and anonymous-storage G candidates. Binding failures fall from 29 to 19; 10 functions reach successor checks, but none passes. A4-A6 are not run because passes stop rising, as specified. This is the measured stopping point, not a dependency wait. G remains partial: the result does not establish the gain from resolving all remaining bindings. The earlier request for a separate qualified handoff was unnecessary; the tested candidates already existed and are consumed here.

## Setup and recorded assumptions

The source cohort is passing Native49/AOT51 (NUMS: 2,042 verified of 21,236, with 19,194 rejected). The uniform sample and seed 20261103 are unchanged. The 25 targets come from docs/paper/experiments.md. ext4_file_read_iter, unix_stream_sendmsg, tcp_sendmsg and tcp_recvmsg are absent, not rejected or Native fallbacks.

Inputs are the exact five immutable E9 20261104T092025Z manifests, objects and frames from committed main 927c92925af5d062e95127437ac73262fb41d424. The production kernel pin is 1891ea03e9496adcbdf9d227d85d8cb2728ef8a9, unchanged at build time. Later shared-tree HEADs are not silently claimed replayed. A0-A2 exclude the uncommitted G/E and provider-contract production drafts. A3 alone consumes the recorded VPOINTER G candidate; no E or production provider-contract draft is included.

The Native reconstruction now uses the production full-LTO native_linkage_names pass and its final NativeSource capture, from main ac4bcf30723f2dbb78187c4185fb372d68b7ac59. All **seven original physical runtime captures are present**. Their prior omission caused 13 sample and three target binding failures; correcting that reconstruction is not credited as a new G mechanism. Old mismatched loads and stale cached receipts are superseded. The initial 15 reported guests are fresh under `results/verify-e10-20261104T101833Z` after the corrected build and after the 08:13 UTC OOM restart.

One Kconfig option, CONFIG_EBPFOS_VERIFIER_ABLATION, defaults off. The private image enables it and uses ebpfos_verifier_ablation=0/1/2/3. Normal builds and the production rule do not adopt A1. The common Native49 build path recompiles 22 affected/dependent units, restores 935 current objects in the 1,016-member archive, links and regenerates canonical BTF/storage metadata. Peak child RSS: 3544156 KiB. The final kernel is identical across arms. A0-A2 use identical BPF inputs; A3 rederives the 29 previously unbound roots with the G candidate against that same diagnostic ELF/BTF and reuses the other 242 configured roots. No kernel address is borrowed from a different image.

A1 joins Native BTF prototypes and aliases to original LLVM definitions, before they become declarations. It records representable own-body constant spans, memory-intrinsic pointer/count pairs and established readonly facts, stopping at calls. Argument-count mismatches gain no inferred argument promises. Unresolved/dynamic own accesses are labelled rather than claimed proved. Existing nullability, pointer, ABI, modeled-reference, context and typed-store checks continue; no unchecked pointer or reference capability is added. Native callee safety/progress and Linux lifetime discipline remain explicit per-function premises.

This follows the experiment's direct-interface hypothesis, not a transitive effect inventory. The design assumes contracts of trusted primitives and checks lifetime where modeled; otherwise Linux source discipline applies. It does not require every caller to prove the Native descendants. A1 is diagnostic: stopping at calls can still miss forwarded input preconditions, and prototype/scalar-index contracts can be incomplete. The forwarding control deliberately does not copy a reader's 32-byte requirement into its caller. That is an uncovered obligation, not a demonstrated sampled bug or permission to adopt A1.

A2 accepts retained inline assembly as hypothetical KOperations. Initialized operands, scalar output widths and registered asm-goto successors are modeled through the existing verifier/JIT paths; precision, CFG and cold-publication handling recognize the same assumption. Machine effects, flags and complete instruction semantics are assumed. Ordinary stores, pure-context restrictions, RCU and callback rules are retained. This is load evidence under a diagnostic model, not execution-equivalence evidence or a complete KOperation implementation.

A3 uses `/workspaces/vpointer-inputs/g-promoted-20261104T100748Z` followed by `g-anonymous-20261104T102407Z` (the latter supplies the frozen compiler/SDK). These are VPOINTER's implementation, not a parallel G repair. Its existing final-binary check records byte-identical consumers for the tested G arm. Only originally unbound objects are recompiled; all roots are still offered. Remaining unresolved symbols are recorded as failures, with no dummy addresses or replacement storage.

The exporter detects a nonzero selector before loading, labels successes diagnostic_pass and exports **no AOT object from any diagnostic arm**. The ordinary collector rejects that tier. No measurement command or passing-image update is run.

## Actual loads

Each arm offers 271 unique roots in five real 2-GiB KVM guests: 64,64,64,64,15. Across four arms there are 1,084 canonical function attempts and 16 explicit configuration-absence records. Bodies are loaded, not executed. Native is zero throughout; a verifier reject remains trusted when fallback succeeds, and unresolved binding remains pipeline_bug.

| Arm | Sample passes | Sample trusted | Sample binding failures | Target passes |
| --- | ---: | ---: | ---: | ---: |
| A0 | 3/250 | 218 | 29 | 0/21 |
| A1 | 5/250 | 216 | 29 | 0/21 |
| A2 | 8/250 | 213 | 29 | 0/21 |
| A3 | 8/250 | 223 | 19 | 0/21 |

There are no lost passes. Native-contract first failures fall from **75 sample + four target cases to zero** in A1, but only two functions additionally pass. Assembly first failures fall from 72 sample +13 target cases to zero in A2, but only three more sample functions pass. Removing a first rejection is not admission gain.

results.csv records all 1,100 measured arm/function rows: tier, next cause/class/mechanism, PC, log level, errors, frozen requirements, Native premises and raw receipt. targets.csv records every target in every measured arm; summary.csv gives totals. A4-A6 have no fabricated tier rows.

## Forecast corrections and A1 soundness review

| Newly passing function | Arm | Frozen requirements | New hypotheses | Delegated Native requirements |
| --- | --- | --- | --- | --- |
| `__x64_sys_dup3` | A1 | C;D;M;O;S | M | C;D;O;S |
| `__x64_sys_setresgid` | A1 | C;D;M;O;S | M | C;D;O;S |
| `__printk_deferred_enter` | A2 | A | A | none |
| `BUG_func` | A2 | A | A | none |
| `quiet_vmstat` | A2 | A;D;G;M;O;P;S | A;M | D;O;S |

The two A1 additions are syscall wrappers. Their actual packaged bodies load three scalar fields from a readonly typed pt_regs input, truncate to the source 32-bit arguments, call ksys_dup3 or __sys_setresgid and return a scalar. The Native boundaries transfer neither a pointer result nor a modeled reference. Source inspection confirms dup3's flag/descriptor/limit validation with locking/cleanup, and setresgid's ID, capability and LSM validation with credential commit/abort.

**No concrete soundness bug was found in either actual A1 addition that a stronger contract would have caught.** Full closure would have blocked these loads, but no named defect is thereby established. This review is under the original syscall context, not proof that A1 is generally sound or that every scalar Native interface is safe. Incomplete forwarded extents, encoded-address inputs and scalar bounds remain possible contract gaps; the constructed forwarding control is not counted as an observed sampled exploit.

For these two wrappers, the C/D/O/S forecast requirements came from Native descendants. Those did not need additional BPF caller mechanisms for the measured loads: they remain trusted Native premises. M is the A1 hypothesis, not a delivered production repair. For quiet_vmstat, G/P already cover its system_state/per-CPU reads, A/M are the new assumptions, and Native descendant D/O/S remain premises. BUG_func's trap is only loaded, never executed.

Each row retains the original forecast set. Newly exposed deciding mechanisms absent from that set are marked not in frozen forecast; included-but-failing families remain partial. Prototype/provenance ambiguity retains B/P. These are observed successors, not an exhaustive future chain or a new deadline forecast. The earlier 6.1 ->4.3 recount alone proves no admission gain.

S, D, O and C remain visible residuals. Sleepability/held-resource, modeled-reference and callback/indirect-call obligations were not broadly removed. Native interior bindings/effects/lifetime remain premises outside caller-modeled state. No transitive-effect or ownership completeness claim is made.

## Largest remaining barrier

After A3, **pointer capability/provenance is largest: 114/250** named P successors. The raw pointer_provenance class has 95; another 19 are `R1 must be referenced or trusted`, classified raw as ownership but semantically pointer preconditions. Those 19 are not evidence of 19 reference-acquire/release failures. Additional B/P interface limitations remain separate.

| Raw next class | Count | Example | Message |
| --- | ---: | --- | --- |
| pointer_provenance | 95 | `bpf_probe_read_compat_str` | R2 invalid mem access 'scalar' |
| btf_prototype | 26 | `lapic_next_event` | failed to find BTF for kernel function |
| memory_bounds | 25 | `devm_remove_action_nowarn` | access beyond struct kobject at off 0 size 416 |
| field_authority | 20 | `trace_print_bitmask_seq` | pointer store: field authority missing for func#0 type=107581 off=112 size=8 |
| ownership | 19 | `component_match_add_release` | R1 must be referenced or trusted |
| unresolved_symbol | 19 | `trace_probe_print_args` | Unresolved original/native extern '.str.17.8623'; load_error=-3 |
| memory_write_authority | 12 | `blk_rq_set_mixed_merge` | pointer store: destination is not writable |
| btf_metadata | 7 | `__traceiter_block_rq_merge` | callx requires a non-NULL trusted BTF function pointer |
| other | 4 | `acpi_ex_add_table` | kernel function native call args#0 pointer type INT char is not supported |
| register_initialization | 3 | `put_timespec64` | R0 !read_ok |
| offset_bounds | 3 | `smp_call_on_cpu` | R4 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) |
| pointer_member_access | 2 | `sysfs_remove_groups` | cannot access ptr member name with moff 0 in struct kobject with off 0 size 56 |
| return_abi | 2 | `acpi_ut_get_region_name` | At subprogram exit R0 is not a scalar result (ptr_) |
| program_context | 1 | `kstrtos8_from_user` | program must be sleepable to call sleepable kfunc _copy_from_user |
| native_entry_abi | 1 | `write_null` | Native entry ABI publication failed: -EPROTOTYPE (-91) |
| verifier_limit | 1 | `_find_first_zero_bit` | The sequence of 65537 jumps is too complex. |
| loop_bound | 1 | `resilient_tas_spin_lock` | infinite loop detected at insn 25 |
| native_argument_width | 1 | `__sbitmap_queue_get_batch` | R0 native input has only its low 32 bits initialized |

These counts are first successors, not how many would pass if that class were removed.

## Targets

All configured targets remain trusted. There are no target binding failures in the corrected image.

| Function | A0 next | A1 next | A2 next | A3 next | A3 message |
| --- | --- | --- | --- | --- | --- |
| `vfs_read` | native_sequence | native_sequence | btf_prototype | btf_prototype | arg#1 pointer type STRUCT file must point to scalar, or struct with scalar |
| `vfs_write` | native_sequence | native_sequence | btf_prototype | btf_prototype | arg#1 pointer type STRUCT file must point to scalar, or struct with scalar |
| `ksys_read` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R9 invalid mem access 'scalar' |
| `ksys_write` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R9 invalid mem access 'scalar' |
| `rw_verify_area` | pointer_provenance | pointer_provenance | pointer_provenance | pointer_provenance | R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | native_call_contract | pointer_provenance | pointer_provenance | pointer_provenance | R1 type=scalar expected=fp |
| `vfs_statx` | native_call_contract | memory_write_authority | memory_write_authority | memory_write_authority | pointer store: destination is not writable |
| `cp_new_stat` | native_sequence | native_sequence | register_initialization | register_initialization | R0 !read_ok |
| `vfs_getattr` | native_call_contract | pointer_member_access | pointer_member_access | pointer_member_access | cannot access ptr member mnt with moff 0 in struct path with off 0 size 16 |
| `page_cache_sync_ra` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R6 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | pointer_provenance | pointer_provenance | pointer_provenance | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | pointer_provenance | pointer_provenance | pointer_provenance | pointer_provenance | R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R5 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | pointer_provenance | pointer_provenance | pointer_provenance | pointer_provenance | R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | native_call_contract | pointer_provenance | pointer_provenance | pointer_provenance | R1 type=scalar expected=fp |
| `futex_wait` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R1 invalid mem access 'scalar' |
| `balance_dirty_pages` | native_sequence | native_sequence | pointer_provenance | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | native_sequence | native_sequence | field_authority | field_authority | pointer store: field authority missing for func#0 type=92069 off=0 size=4 |

## Validation, cleanup and stopping point

The focused existing C++ fixture passes original-body/alias/own-span/stop-at-call/forwarded-mutation controls. The three export collector cases pass, including diagnostic quarantine. The final diagnostic image builds; every offered root joins to its raw load; all diagnostic object CSVs are empty and no diagnostic tier is verified. Commands, source deltas, per-batch receipts and Native premises are in config.json and body-review.csv.

The incorrectly resumed production provider replay was stopped on the maintainer's correction. No production-contract commit was made. Its owned uncommitted source changes were withdrawn, and its rebuildable scratch was removed; small cancellation/unit receipts remain. Only E10 diagnostic changes are proposed here. Other workstreams' dirty work, passing rung-1 inputs and rung-2 inputs are retained.

Measured cleanup removed **3,618,779,136 allocated file bytes** from owned inactive closure/trial/provider outputs and restored caches. This is allocated file storage, not a net concurrent free-space delta. The completed Native build, packaging and focused-unit scratch trees were removed after their readers exited; the prepared image, original source IR and receipts remain. Peak scratch stayed below the 15-GB bound.

A3 consumed the available G candidate and reached a pass plateau. A4-A6 stop by the experiment rule; no inference of their zero gain is made. The largest reached residual is P (114/250 sample successors), with 19 G binding failures still visible. This step changes experiment records only; A1 remains diagnostic and the production contract rule is unchanged.

## A3 binding successors

| Function | A3 next class | Message |
| --- | --- | --- |
| `acpi_ex_add_table` | other | kernel function native call args#0 pointer type INT char is not supported |
| `adr_show` | pointer_provenance | R2 bitwise operator &= on pointer prohibited |
| `acpi_ut_get_region_name` | return_abi | At subprogram exit R0 is not a scalar result (ptr_) |
| `print_other_cpu_stall` | field_authority | pointer store: field authority missing for func#0 type=54 off=0 size=4 |
| `alloc_pci_root_info` | pointer_provenance | Possibly NULL pointer passed to trusted arg0 |
| `msi_setup_device_data` | btf_prototype | arg#0 requires a matching typed native callback |
| `bpf_validate_kop_proof_seq` | pointer_provenance | R9 invalid mem access 'mem_or_null' |
| `idle_threads_init` | pointer_provenance | R0 pointer arithmetic on ptr_or_null_ prohibited, null-check it first |
| `rcu_tasks_bootup_oddness` | pointer_provenance | Possibly NULL pointer passed to trusted arg2 |
| `devt_from_partuuid` | pointer_provenance | Possibly NULL pointer passed to trusted arg0 |

This A3 step additionally reclaimed **87,101,440 allocated file bytes** (319 completed intermediate files, no open readers). Source/final/load IR and the actual G load inputs remain. Cumulative recorded cleanup is **3,705,880,576 bytes**; the prior 3,618,779,136 bytes are not credited again to this step.

Among A3 sample successors, mechanisms absent from the frozen per-function forecast are: P: 29, E: 20, G: 11, W: 6, L: 1, T: 1. These counts identify missing caller-level forecast entries, not guaranteed gain if supplied. W denotes the retained typed-store authority checks; it is not permission to weaken them. B/P and unclassified messages stay explicit in the CSV instead of being assigned a favorable mechanism.

## A3 pointer origins: actual failure sites

The114 are selected by the original A3 next mechanism P, not by a source idiom
search. A fresh level7 diagnostic replay of all271 configured roots preserves
A3's8/250 passes. Its instruction/register trace locates every one of the114
failures. [pointer-origins.csv](pointer-origins.csv) records each actual PC,
source expression, source line, original LLVM input, compiled object and state
witness. The original first normal load still owns each tier; the detailed log
is the loader's existing second rejected-load retry.

These are mutually exclusive primary source origins, not counts of every
pointer mechanism inside a body. Secondary issues stay in the row. There are
95 raw pointer-provenance failures and19 trusted-argument preconditions; the
latter do not establish acquired-reference failures.

| Source origin of the rejected pointer | Functions | Two actual examples |
| --- | ---: | --- |
| Entry/forwarded parameter contract, including callback data | 49 | `bdi_split_work_to_wbs`: `base_work` is trusted-but-nullable at its first byte read. `component_match_add_release`: original `parent` is untrusted at `__component_match_add`. |
| Pointer loaded from an ordinary typed/opaque field | 19 | `atime_needs_update`: `path->mnt` becomes scalar when read from a16-byte memory entry. `set_cred_ucounts`: `new->ucounts` is a typed nullable/untrusted pointer at `old_ucounts->ns`. |
| Original static/global storage or its pointer cells | 13 | `eventfs_create_dir`: `kmalloc_caches[type][index]` is nullable at the allocator call. `set_anon_super`: `&unnamed_dev_ida` has BTF identity but lacks trust at `ida_alloc_range`. |
| Per-CPU/current-task result | 12 | `__x64_sys_getsid`: current-task assembly yields scalar before `task->signal`. `idle_threads_init`: valid-CPU selection still leaves `bpf_per_cpu_ptr` nullable before its field displacement. |
| List traversal/enclosing-object recovery (`container_of`) | 8 | `ctx_event_to_rotate`: sentinel-checked `list_head` still fails at container displacement -32. `update_cond_flag`: a sentinel check precedes the negative-offset `event_trigger_data` field read. |
| Integer/promoted/Native-result boundary representation | 5 | `get_setup_data_total_num`: `memremap` returns scalar and a real NULL check does not restore its source type. `bp_constraints_lock`: LLVM takes promoted `task_struct *%.480.val`, while entry BTF labels R1 `perf_event *`. |
| Pointer arithmetic/address observation | 3 | `adr_show`: `buf` was NULL-checked, then `offset_in_page`'s mask is rejected. `memcmp_pages`: `page_to_virt` subtracts unbounded `vmemmap_base` from a page pointer. |
| Legitimate NULL at a Native interface | 3 | `intel_microcode_sanity_check` and `rcu_tasks_bootup_oddness` both reach printk's explicit NULL `dev_info` argument to `vprintk_emit`. |
| Integer/union field holding a pointer | 2 | `rb_insert_color`: `__rb_parent_color` is an integer carrier for the parent. `virtqueue_reset_packed`: source accesses packed `vring.device`, but the BTF walk names an overlapping union arm. |

The boundary group also includes packed `fdget` return handling and integer
BPF helper entry arguments. It is not ordinary missing trust. The actual
`memremap` source checks NULL, and `ioctl_file_clone` checks its packed handle;
classifying either as an unchecked nullable Native result would be wrong.
The global and field groups also include values that Linux uses under an
invariant, but their immediate origins are retained rather than merged into a
single nullable bucket.

The largest generic production candidate is **derive and propagate the
source's argument contracts through the physical entry and Native binding**:
correct pointee/byte span, nullable versus required non-NULL, trust and address
space. Its49 occurrences are the largest first-origin group, **not49 newly
verified functions**, nor evidence that one nonnull annotation suffices. The
experiment's A4 assumptions are not an implementation or soundness proof of
that rule. Subsequent BTF representation, bounds, stores and context checks
still decide admission.

The design permits source-precondition inference explicitly (verifier-scope
option B):

> A pointer that the Linux source dereferences without a check is non-NULL and trusted in the version too, through stock argument annotations inferred from the source.

Its implementation must also satisfy:

> Every mechanism applies to all instances at once: all functions, all binding points, all types and all objects, derived automatically from the source and BTF.

This authorizes a generic derivation with caller obligations, not unchecked
capabilities. Optional inputs stay optional: `copy_array` calls NULL-tolerant
`ksize`, ACPI handles may be optional, GUP validates optional outputs, and
zero-length sorting has a different requirement from a positive-length access.
Scalar user addresses must retain their user-address contract. Typed-store
value, ownership-transfer and modeled RCU/reference checks remain obligations.
The promoted `bp_constraints_lock` mismatch belongs to ABI repair, not a reason
to assert that a `perf_event` pointer is a `task_struct` pointer.
