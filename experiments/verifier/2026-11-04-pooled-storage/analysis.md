# G: recover pooled anonymous original/native storage

## Question and mechanism

Can the existing source/native binder recover one immutable anonymous object after ConstantMerge retains several original source positions? The previous single-position proof leaves 19 sampled roots blocked before the verifier.

Extend `SourceStaticVariables` to retain the complete set of anonymous source origins, with the original compilation unit when debug metadata still records it. Resolve every origin independently through native DWARF. All must identify the same address and section of one complete ELF allocation. Then check the complete original initializer representation. Byte equality never selects a candidate allocation. Missing original compile-unit membership uses the pre-existing unique-native-instance fallback; a known native unit cannot be replaced by another unit's instance. Multiple native locations, unresolved/encoded instances, conflicting original claims, different native objects or changed representation retain the ordinary unresolved reference.

The existing constant, unnamed-address, primitive sequential initializer, address-space, thread-local, annotation and expression restrictions remain. Named declaration identity, typed BTF/storage proofs and all verifier rules are unchanged. There is no suffix guessing, function-specific rule, private production initializer, native-tier escape or ordinary-path check.

## Actual focused production replay

Use the same frozen Native49 source bodies, matched kernel and compiler baseline as the preceding anonymous-storage replay. Overlay only this owned binder change and rebuild both affected consumers, `kernel-globals.so` and `field-tool`. All 28 roots are freshly lowered, packaged, emitted and offered in one new canonical KVM load batch. The cohort contains the 19 remaining G roots and nine prior successes, so a binder regression cannot be hidden by selecting only new candidates.

| Outcome in the 28-root cohort | Before | After |
| --- | ---: | ---: |
| Original/native binding failure | 19 | 9 |
| Trusted, reached verifier | 9 | 19 |
| Verified | 0 | 0 |
| Native | 0 | 0 |

Newly verified **0**. All nine earlier successes retain their previous actual tiers and next diagnostics. Ten additional roots clear G and expose these actual next barriers:

| Function | Next barrier |
| --- | --- |
| `trace_probe_print_args` | pointer_provenance: R1 pointer arithmetic on trusted_ptr_or_null_ prohibited, null-check it first |
| `acpi_ut_repair_name` | native_call_contract: native function acpi_os_vprintf requires a complete memory contract |
| `btf_type_str` | return_abi: At subprogram exit R0 is not a scalar result (ptr_) |
| `param_get_ulong` | pointer_provenance: R2 invalid mem access 'scalar' |
| `acpi_ds_eval_buffer_field_operands` | native_call_contract: native function acpi_ds_create_operands requires a complete memory contract |
| `acpi_set_gpe_wake_mask` | native_call_contract: native function _raw_spin_lock requires a complete memory contract |
| `module_remove_driver` | native_call_contract: native function kernfs_remove_by_name_ns requires a complete memory contract |
| `acpi_get_madt_revision` | native_call_contract: native function acpi_get_table requires a complete memory contract |
| `acpi_ds_exec_end_op` | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `queue_max_wzeroes_unmap_sectors_show` | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |

This is four pointer-provenance, five native-contract and one return-ABI failure. Their owners retain the corresponding mechanisms; no missing Native memory contract is declared complete here. `tsx_parse_cmdline` also recovers its original `.str.12.23127`, but then exposes another unresolved original/native object `.str.5.22545`; it receives no root-clearance credit.

The remaining nine G roots are:

| Function | Actual unresolved symbol |
| --- | --- |
| `container_dev_init` | `.str.1.22089` |
| `trace_event_raw_event_sched_prepare_exec` | `.str.55.23161` |
| `trace_raw_output_iomap_readpage_class` | `.str.6.15265` |
| `entry_prepare` | `.str.36.11206` |
| `pm_profile_show` | `.str.5.22083` |
| `trace_raw_output_pstate_sample` | `.str.18.8366` |
| `trace_set_options` | `.str.100.7538` |
| `tsx_parse_cmdline` | `.str.5.22545` |
| `trace_raw_output_percpu_alloc_percpu` | `.str.35.17938` |

Every result joins uniquely to one of the 28 raw production load rows. Exporter rc 1 records the nine remaining binding failures; actual verifier refusals remain trusted. [results.csv](results.csv) retains all deciding barriers, and [config.json](config.json) records commands, immutable inputs, final SDK, matched kernel and raw load receipts. This is a focused binding result, not a whole-class or whole-image verified-share result. No `tools.eval measure` or E9 refresh is run.

## Focused unit and load checks

Extend the existing merged-storage fixture, without adding a pytest node. Compile its anonymous literal in two translation units and merge those inputs so the real LLVM and native DWARF carry both distinct source positions on one allocation. The original named-array control remains separate in the native fixture. The host driver checks successful pooled and wide-literal binding, promotion/renaming, changed bytes, mutation, duplicate claims, a false position, and adding an unrelated valid origin. The unrelated origin must make the entire pooled proof fail.

The final existing guest test passes: **1 passed** in **36.37 seconds**, with the existing marker warning. Its original named-array `alias_step` runs as ordinary verified BPF and makes **4096 comparisons, 0 errors** against the native oracle. Anonymous identity is checked on the host through the production binder. The execution adapter uses independent map storage; it does not demonstrate in-place reads of native/Linux objects.

Failed trials remain visible: an LLVM API compilation error, an over-strict compile-unit requirement caught by the nine-root regression control, a same-TU fixture that did not retain two origins, and overly broad native-fixture ConstantMerge that changed its named control. The corrected final code is rebuilt and freshly replayed; failed trials earn no admission credit.

## Limits and next step

G falls again, so continue the remaining nine exact-storage obligations before E enclosing-object extents and offsets. Unrepresented origins, distinct native allocations, partial allocations and unsupported representations remain unresolved. No claim is made that the ten newly exposed verifier barriers have been cleared.

Reclaimed **66338816 allocated bytes** after all owned jobs completed: duplicate immutable source inputs, completed owned tool/verdict caches, Python caches and the disposable guest filesystem. Raw receipts, original source units and final binaries remain. No peer scratch was removed; own `/var/tmp` scratch is cleaned and stayed below 15 GB.
