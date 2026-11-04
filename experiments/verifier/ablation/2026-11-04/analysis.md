# E10: matched real-load barrier removal

The fixed sample passes **3 -> 5 -> 8 / 250** in A0/A1/A2. A1 adds two diagnostic passes; A2 adds three. **New production verified functions: zero.** All 21 configured paper targets still reject; four targets have no definition in this configuration. Only A0 runs production policy. No A1/A2 result is published as verified or enters the six numbers.

**A3-A6 are not measured.** The latest qualified E9 explicitly excludes VPOINTER's unfinished G/E draft and still has 29 unresolved sample bindings. No qualified G handoff was available when this step was recorded; the coordinator was asked which candidate to consume. A3 cannot honestly be called storage-barrier removal by repeating A2. Its dependent arms are not zero-pass observations. This landed step contains the diagnostic switches and complete corrected A0-A2 records; E10 remains incomplete at that external dependency.

## Setup and recorded assumptions

The source cohort is passing Native49/AOT51 (NUMS: 2,042 verified of 21,236, with 19,194 rejected). The uniform sample and seed 20261103 are unchanged. The 25 targets come from docs/paper/experiments.md. ext4_file_read_iter, unix_stream_sendmsg, tcp_sendmsg and tcp_recvmsg are absent, not rejected or Native fallbacks.

Inputs are the exact five immutable E9 20261104T092025Z manifests, objects and frames from committed main 927c92925af5d062e95127437ac73262fb41d424. The production kernel pin is 1891ea03e9496adcbdf9d227d85d8cb2728ef8a9, unchanged at build time. Later shared-tree HEADs are not silently claimed replayed. No uncommitted G/E or provider-contract production draft is included.

The Native reconstruction now uses the production full-LTO native_linkage_names pass and its final NativeSource capture, from main ac4bcf30723f2dbb78187c4185fb372d68b7ac59. All **seven original physical runtime captures are present**. Their prior omission caused 13 sample and three target binding failures; correcting that reconstruction is not credited as a new G mechanism. Old mismatched loads and stale cached receipts are superseded. All 15 reported guests are fresh under `results/verify-e10-20261104T101833Z` after the corrected build and after the 08:13 UTC OOM restart.

One Kconfig option, CONFIG_EBPFOS_VERIFIER_ABLATION, defaults off. The private image enables it and uses ebpfos_verifier_ablation=0/1/2. Normal builds and the production rule do not adopt A1. The common Native49 build path recompiles 22 affected/dependent units, restores 935 current objects in the 1,016-member archive, links and regenerates canonical BTF/storage metadata. Peak child RSS: 3544156 KiB. The final kernel and BPF inputs are identical across arms.

A1 joins Native BTF prototypes and aliases to original LLVM definitions, before they become declarations. It records representable own-body constant spans, memory-intrinsic pointer/count pairs and established readonly facts, stopping at calls. Argument-count mismatches gain no inferred argument promises. Unresolved/dynamic own accesses are labelled rather than claimed proved. Existing nullability, pointer, ABI, modeled-reference, context and typed-store checks continue; no unchecked pointer or reference capability is added. Native callee safety/progress and Linux lifetime discipline remain explicit per-function premises.

This follows the experiment's direct-interface hypothesis, not a transitive effect inventory. The design assumes contracts of trusted primitives and checks lifetime where modeled; otherwise Linux source discipline applies. It does not require every caller to prove the Native descendants. A1 is diagnostic: stopping at calls can still miss forwarded input preconditions, and prototype/scalar-index contracts can be incomplete. The forwarding control deliberately does not copy a reader's 32-byte requirement into its caller. That is an uncovered obligation, not a demonstrated sampled bug or permission to adopt A1.

A2 accepts retained inline assembly as hypothetical KOperations. Initialized operands, scalar output widths and registered asm-goto successors are modeled through the existing verifier/JIT paths; precision, CFG and cold-publication handling recognize the same assumption. Machine effects, flags and complete instruction semantics are assumed. Ordinary stores, pure-context restrictions, RCU and callback rules are retained. This is load evidence under a diagnostic model, not execution-equivalence evidence or a complete KOperation implementation.

The exporter detects a nonzero selector before loading, labels successes diagnostic_pass and exports **no AOT object from any diagnostic arm**. The ordinary collector rejects that tier. No measurement command or passing-image update is run.

## Actual loads

Each arm offers 271 unique roots in five real 2-GiB KVM guests: 64,64,64,64,15. Across three arms there are 813 canonical function attempts and 12 explicit configuration-absence records. Bodies are loaded, not executed. Native is zero throughout; a verifier reject remains trusted when fallback succeeds, and unresolved binding remains pipeline_bug.

| Arm | Sample passes | Sample trusted | Sample binding failures | Target passes |
| --- | ---: | ---: | ---: | ---: |
| A0 | 3/250 | 218 | 29 | 0/21 |
| A1 | 5/250 | 216 | 29 | 0/21 |
| A2 | 8/250 | 213 | 29 | 0/21 |

There are no lost passes. Native-contract first failures fall from **75 sample + four target cases to zero** in A1, but only two functions additionally pass. Assembly first failures fall from 72 sample +13 target cases to zero in A2, but only three more sample functions pass. Removing a first rejection is not admission gain.

results.csv records all 825 measured arm/function rows: tier, next cause/class/mechanism, PC, log level, errors, frozen requirements, Native premises and raw receipt. targets.csv records every target in every measured arm; summary.csv gives totals. A3-A6 have no fabricated tier rows.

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

After A2, **pointer capability/provenance is largest: 108/250** named P successors. The raw pointer_provenance class has 89; another 19 are `R1 must be referenced or trusted`, classified raw as ownership but semantically pointer preconditions. Those 19 are not evidence of 19 reference-acquire/release failures. Additional B/P interface limitations remain separate.

| Raw next class | Count | Example | Message |
| --- | ---: | --- | --- |
| pointer_provenance | 89 | `bpf_probe_read_compat_str` | R2 invalid mem access 'scalar' |
| unresolved_symbol | 29 | `acpi_ex_add_table` | Unresolved original/native extern '_acpi_module_name.19054'; load_error=-3 |
| btf_prototype | 25 | `lapic_next_event` | failed to find BTF for kernel function |
| memory_bounds | 25 | `devm_remove_action_nowarn` | access beyond struct kobject at off 0 size 416 |
| ownership | 19 | `component_match_add_release` | R1 must be referenced or trusted |
| field_authority | 19 | `trace_print_bitmask_seq` | pointer store: field authority missing for func#0 type=107581 off=112 size=8 |
| memory_write_authority | 12 | `blk_rq_set_mixed_merge` | pointer store: destination is not writable |
| btf_metadata | 7 | `__traceiter_block_rq_merge` | callx requires a non-NULL trusted BTF function pointer |
| other | 3 | `icl_update_topdown_event` | kernel function native call args#0 pointer type INT unsigned long is not supported |
| register_initialization | 3 | `put_timespec64` | R0 !read_ok |
| offset_bounds | 3 | `smp_call_on_cpu` | R4 is ptr_cpumask invalid variable offset: off=0, var_off=(0x0; 0x1ffffff8) |
| pointer_member_access | 2 | `sysfs_remove_groups` | cannot access ptr member name with moff 0 in struct kobject with off 0 size 56 |
| program_context | 1 | `kstrtos8_from_user` | program must be sleepable to call sleepable kfunc _copy_from_user |
| native_entry_abi | 1 | `write_null` | Native entry ABI publication failed: -EPROTOTYPE (-91) |
| return_abi | 1 | `btf_base_btf` | At subprogram exit R0 is not a scalar result (untrusted_ptr_or_null_) |
| verifier_limit | 1 | `_find_first_zero_bit` | The sequence of 65537 jumps is too complex. |
| loop_bound | 1 | `resilient_tas_spin_lock` | infinite loop detected at insn 25 |
| native_argument_width | 1 | `__sbitmap_queue_get_batch` | R0 native input has only its low 32 bits initialized |

These counts are first successors, not how many would pass if that class were removed.

## Targets

All configured targets remain trusted. There are no target binding failures in the corrected image.

| Function | A0 next | A1 next | A2 next | A2 message |
| --- | --- | --- | --- | --- |
| `vfs_read` | native_sequence | native_sequence | btf_prototype | arg#1 pointer type STRUCT file must point to scalar, or struct with scalar |
| `vfs_write` | native_sequence | native_sequence | btf_prototype | arg#1 pointer type STRUCT file must point to scalar, or struct with scalar |
| `ksys_read` | native_sequence | native_sequence | pointer_provenance | R9 invalid mem access 'scalar' |
| `ksys_write` | native_sequence | native_sequence | pointer_provenance | R9 invalid mem access 'scalar' |
| `rw_verify_area` | pointer_provenance | pointer_provenance | pointer_provenance | R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | native_call_contract | pointer_provenance | pointer_provenance | R1 type=scalar expected=fp |
| `vfs_statx` | native_call_contract | memory_write_authority | memory_write_authority | pointer store: destination is not writable |
| `cp_new_stat` | native_sequence | native_sequence | register_initialization | R0 !read_ok |
| `vfs_getattr` | native_call_contract | pointer_member_access | pointer_member_access | cannot access ptr member mnt with moff 0 in struct path with off 0 size 16 |
| `page_cache_sync_ra` | native_sequence | native_sequence | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | native_sequence | native_sequence | pointer_provenance | R6 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | pointer_provenance | pointer_provenance | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | pointer_provenance | pointer_provenance | pointer_provenance | R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | native_sequence | native_sequence | pointer_provenance | R5 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | pointer_provenance | pointer_provenance | pointer_provenance | R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | native_sequence | native_sequence | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | native_sequence | native_sequence | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration | not_in_configuration | No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | native_call_contract | pointer_provenance | pointer_provenance | R1 type=scalar expected=fp |
| `futex_wait` | native_sequence | native_sequence | pointer_provenance | R1 invalid mem access 'scalar' |
| `balance_dirty_pages` | native_sequence | native_sequence | pointer_provenance | R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | native_sequence | native_sequence | field_authority | pointer store: field authority missing for func#0 type=92069 off=0 size=4 |

## Validation, cleanup and unfinished arms

The focused existing C++ fixture passes original-body/alias/own-span/stop-at-call/forwarded-mutation controls. The three export collector cases pass, including diagnostic quarantine. The final diagnostic image builds; every offered root joins to its raw load; all diagnostic object CSVs are empty and no diagnostic tier is verified. Commands, source deltas, per-batch receipts and Native premises are in config.json and body-review.csv.

The incorrectly resumed production provider replay was stopped on the operator's correction. No production-contract commit was made. Its owned uncommitted source changes were withdrawn, and its rebuildable scratch was removed; small cancellation/unit receipts remain. Only E10 diagnostic changes are proposed here. Other lanes' dirty work, passing rung-1 inputs and rung-2 inputs are retained.

Measured cleanup removed **3,618,779,136 allocated file bytes** from owned inactive closure/trial/provider outputs and restored caches. This is allocated file storage, not a net concurrent free-space delta. The completed Native build, packaging and focused-unit scratch trees were removed after their readers exited; the prepared image, original source IR and receipts remain. Peak scratch stayed below the 15-GB bound.

A3 must consume VPOINTER's exact original/native bindings; no parallel G repair, dummy address, copied buffer or byte-only identity is introduced. The recorded qualified G state still leaves 29 sample bindings unresolved. A4-A6 cannot be presented as cumulative A3 successors until that input exists. Stop here after publishing this measured step; the largest reached residual is P, while the G handoff remains outstanding.
