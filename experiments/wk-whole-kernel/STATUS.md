# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; caller results below | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; caller results below | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; caller results below | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; caller results below | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; caller results below | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; caller results below | U |
Six selected hubs have native declarations in image `fb4facfe88af`; the fixed scoped check changed no compiled/own-body/closure counts. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

Last completed `wk-20261012T212637Z`: **18,314 compiled / 3,243 own-body admitted / 2,905 closure-complete**, each out of **20,965 originals**. Versus `163930Z`: +5 compiled (12 gained/7 lost), +59 own-body (87/28), +33 closure-complete (43/10). Canonical IR/source BTF match; compiler/image context changed, so this is a joint-context delta. [Analysis/CSV](../../docs/history/wk-runs/wk-20261012T212637Z.md).

BusyBox: **55/1,012 (5.43%) admitted with closure**; 80% target 810, gap 755. Largest overlapping blockers: `vma_interval_tree_augment_rotate` 849 (V); `_find_next_bit` 848 (U); `pcpu_next_md_free_region` 848 (U). Boot and executed replacement remain untested.

BusyBox next layer, assuming `vma_interval_tree_augment_rotate`, `_find_next_bit` and `pcpu_next_md_free_region` admit (completed `212637Z`, overlapping paths; hypothetical): `_find_next_zero_bit` 847 (infinite loop/U); `pcpu_chunk_refresh_hint` 847 (infinite loop/U); `__anon_vma_interval_tree_augment_rotate` 846 (BTF bounds/V); `__ebpfos_callback_151` 846 (nullable access/V); `_find_last_bit` 846 (instruction limit, unchecked/U); `ktime_get_coarse_real_ts64_mg` 846 (infinite loop/U); `pcpu_block_refresh_hint` 846 (NULL arithmetic/V); `pcpu_chunk_relocate` 846 (invalid pointer access/V); `strcmp` 846 (infinite loop/U); `xattr_resolve_name` 846 (argument ABI, unchecked/V); `__bitmap_clear` 845 (NULL arithmetic/V); `__default_send_IPI_dest_field` 845 (scalar access/V); `__ebpfos_callback_152` 845 (scalar access/V); `__lookup_mnt` 845 (infinite loop/U); `__put_unused_fd` 845 (nullable access/V). [Analysis/CSV](../../docs/history/wk-runs/wk-busybox-next-layer-20261013.md).

Completed native callers without own-body admission (297): dependency not compiled 179; unresolved indirect targets 44 (SC); small-return ABI 9 (V); byte-buffer authority 7 (V); other causes 58. Eleven registered entries supply 393 marked edges on 342 original callers: 45 own-body admitted, 32 closed, included above. [Ranking/CSV](../../docs/history/wk-runs/wk-native-callers-20261013.md). P `2ae9fe284` repairs 215 lost typed declarations across 179 callers; [handoff/CSV](../../docs/history/wk-runs/wk-declaration-handoff-20261013.md), next boundary only; admission pending.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13123 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2204 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 359 | V |
| loop_bound: infinite loop detected at insn # | 197 | U |
| verifier_limit: The sequence of # jumps is too complex. | 184 | U |
| pointer_provenance: # invalid mem access 'scalar' | 141 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 114 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 109 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| inline assembly: opcode=STI; effect instruction requires its lowering: STI | 42 | P |
| codegen: unimplemented opcode | 0 | U |

Callees ranked by all compiled functions blocked (overlapping): `dr_node_release` 13,277; `fwnode_property_read_int_array` 13,275; `do_swap` 13,272; `ktime_get_real_ts64` 13,271; `fwnode_get_next_child_node` 13,270 (SC). Full causes, idioms and named flags: `results/wk-history/wk-20261012T212637Z.tar.gz`.

Admission is named global-body success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Closure requires every recorded eBPF dependency, including auxiliaries, to admit. Compiler-marked native calls satisfy dependencies; native bodies get no eBPF credit. Missing checks remain unchecked; no placeholders or entry execution.

Active sole run `wk-20261013T025513Z`: **18,438 originals / 537 auxiliaries compiled**; preparation complete, 17,222 load objects; KVM admission/closure pending. [Preparation/CSV](../../docs/history/wk-runs/wk-load-preparation-20261013.md). Recipe `80d5401cc09f` and 34 artifacts stay frozen; image `11d33b167c3e`, four CPUs/4096 MiB, unchanged limits. Prepared graph: 637 auxiliaries, 1,162 native edges on 717 original callers. [Checkpoint/CSV](../../docs/history/wk-runs/wk-20261013T025513Z.md). Next boundary: P image `533673dfcfd0`, 120 registrations and 63 preparation failures (55 extents/6 prototypes/2 ABI); [handoff/CSV](../../docs/history/wk-runs/wk-native-source-prototypes-handoff-20261013.md).

Declared set: **183 functions** ([Entries](../../docs/native-set.md#entries)). Newly selected `__wrgsbase_inactive` blocks 13,376 compiled functions, including 12,961 originals; registered in the queued image, caller admission pending. BusyBox compilation is 846/1,012, with 699 compiled paths reaching that helper. Source reach is no predicted gain. [Selection/CSV](../../docs/history/wk-runs/wk-native-gs-boundary-selection-20261013.md).

Load-preparation refuses 1,752 known missing emitted callees (1,672 originals/80 auxiliaries); exception/native-import objects retain their path. [149 host controls/CSV](../../docs/history/wk-runs/wk-load-dependencies-20261013.md). An abandoned-history lookup failure was repaired and the frozen run resumed; [106 controls/CSV](../../docs/history/wk-runs/wk-archive-baseline-recovery-20261013.md).

The completed run had 0 load-cache hits/18,845 misses. Verdict keys now use complete object content, image/BTF, loader, unchanged limits and relevant authority rows; a changed image requires fresh verification. [Cache controls/CSV](../../docs/history/wk-runs/wk-verdict-cache-20261013.md). Cache remains bounded at 190 GB, linked/active inputs protected; root free exceeds 300 GiB. [Collection/CSV](../../docs/history/wk-runs/wk-cache-gc-20261013.md). Raw retires after analysis/CSV push.
