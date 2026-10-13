# wk-20261013T140427Z: joined compilation changes

Raw: `results/wk-20261013T140427Z/compile.zip`, `compilation-only.jsonl.gz`, `compiler-checkpoint.json.gz`, and `compile-delta-readback/`. [Named changes and complete diagnostics CSV](wk-20261013T140427Z-compile-delta.csv); [batch analysis/counts CSV](wk-20261013T140427Z.md).

Compilation completed for **18,435/20,965 originals**, plus **531 auxiliaries**. Against completed `wk-20261013T084455Z`, the original count rises by **5: 13 gained, 8 lost**. Canonical IR/source BTF and selected image match. This compares compiler contexts; the bad metadata producer and causal commits remain unisolated.

Seven losses stop in `llc-18` codegen with actual return code −11 and DWARF-finalization stack frames: `bpf_mprog_pos_after`, `bpf_mprog_pos_before`, `copy_map_value`, `swiotlb_init_io_tlb_pool`, `tnum_sbin`, `vgacon_adjust_height`, `vgacon_do_font_op` (**WK triage**). `msr_init` stops in `types` with return code 1 and unresolved indirect call targets (**SC triage**). These owners route investigation, not proven causal responsibility. The CSV includes every lost function's exact diagnostic and leaves causal commits blank.

Only `tnum_sbin` among these eight had prior own-body and closure admission. Current compilation losses do not yet establish the complete set of admission losses: preparation and KVM can provide additional named-body changes. Current verifier, closure and BusyBox totals remain pending. No new compiler invocation, KVM batch, metadata stripping or placeholder body was used for this readback; the active compiler/image/limits remain fixed.

The saved readback independently compares all original named flags, matches the checkpoint's 13/8 sets, and checks each lost row against its actual compressed stage log. The adjacent 21-row CSV is 14,195 bytes with LF line endings. Raw remains until this analysis and extract are pushed.
