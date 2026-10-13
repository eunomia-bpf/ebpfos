# BusyBox blockers after three assumed own-body admissions

Raw readback: `results/wk-20261012T212637Z/busybox-next-layer-readback.json.gz` and
`busybox-next-layer-readback.py.gz`. [CSV](wk-busybox-next-layer-20261013.csv). Inputs are the completed,
audited cohort's retained `results/wk-history/wk-20261012T212637Z.tar.gz` and the canonical
1,012-function BusyBox trace. No compiler or KVM batch is started; the active
`wk-20261013T025513Z` compiler, image, worker configuration and limits stay fixed.

Treat only `vma_interval_tree_augment_rotate`, `_find_next_bit` and
`pcpu_next_md_free_region` as having admitted own bodies. Remove those three
named barriers from the completed report's full blocker ranking, retain every
other observed barrier and all source/native-edge handling, and sort descending
by distinct BusyBox paths blocked, then function name for ties. Their callees
remain obligations. This does not treat their whole closures as repaired.

The completed summary was generated with all auxiliary verdicts present (zero
unavailable auxiliary records). Use its actual failure causes and owners rather
than reconstructing auxiliary rejection from the compact historical original
flags. Independently traversing the saved graph reproduces all 18 counts:
three assumptions and 15 remaining blockers. Each nonclosed trace root counts
once for each blocker; these overlapping counts cannot be added into an
admission gain. The 55 measured closure admissions and 2,905 whole-image closure
headline remain unchanged. No hypothetical closure total is claimed.

| Rank | Function | BusyBox paths blocked | Completed normalized cause | Owner | Completed state |
|---:|---|---:|---|---|---|
| 1 | `_find_next_zero_bit` | 847 | loop_bound: infinite loop detected at insn # | U | rejected |
| 2 | `pcpu_chunk_refresh_hint` | 847 | loop_bound: infinite loop detected at insn # | U | rejected |
| 3 | `__anon_vma_interval_tree_augment_rotate` | 846 | memory_bounds: access beyond BTF type bounds | V | rejected |
| 4 | `__ebpfos_callback_151` | 846 | pointer_provenance: # invalid mem access 'mem_or_null' | V | rejected |
| 5 | `_find_last_bit` | 846 | verifier_limit: BPF program is too large. Processed # insn | U | not_checked |
| 6 | `ktime_get_coarse_real_ts64_mg` | 846 | loop_bound: infinite loop detected at insn # | U | rejected |
| 7 | `pcpu_block_refresh_hint` | 846 | pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | V | rejected |
| 8 | `pcpu_chunk_relocate` | 846 | pointer_provenance: # invalid mem access '<symbol>' | V | rejected |
| 9 | `strcmp` | 846 | loop_bound: infinite loop detected at insn # | U | rejected |
| 10 | `xattr_resolve_name` | 846 | codegen: unsupported argument ABI | V | not_checked |
| 11 | `__bitmap_clear` | 845 | pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | V | rejected |
| 12 | `__default_send_IPI_dest_field` | 845 | pointer_provenance: # invalid mem access 'scalar' | V | rejected |
| 13 | `__ebpfos_callback_152` | 845 | pointer_provenance: # invalid mem access 'scalar' | V | rejected |
| 14 | `__lookup_mnt` | 845 | loop_bound: infinite loop detected at insn # | U | rejected |
| 15 | `__put_unused_fd` | 845 | pointer_provenance: # invalid mem access 'mem_or_null' | V | rejected |

`__ebpfos_callback_151` is the retained auxiliary called by
`vma_interval_tree_insert` and `vma_interval_tree_insert_after`;
`__ebpfos_callback_152` is called by `vma_interval_tree_remove`. Both call the
assumed rotate function, but their own recorded nullable/scalar access stops
remain in this conditional ranking. `_find_last_bit` and `xattr_resolve_name`
are unchecked at the named-body level, with their observed load/preparation
limits retained; they are not labeled named verifier rejections.
