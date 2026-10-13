# Seven previous DWARF stops now emit in the active batch

Raw: `results/wk-20261013T184705Z/callback-metadata-adoption/`, with the
active batch's `compile/<id>/codegen.gz` and `identity.json.gz`.
[Named exits and pending functions](wk-20261013T184705Z-callback-metadata-adoption.csv).

Actual frozen-batch host codegen returns **0 for all seven** previous
DWARF-finalization crashes: `bpf_mprog_pos_after`, `bpf_mprog_pos_before`,
`copy_map_value`, `swiotlb_init_io_tlb_pool`, `tnum_sbin`,
`vgacon_adjust_height` and `vgacon_do_font_op`. The first five logs are
byte-identical to the earlier published checkpoint; its five-function
readback and checker remain compressed alongside the seven-function update.
The original-function identities come from the current prepared inventory;
the previous compiler failures come from the completed `140427Z` table.

This is batch adoption feedback after the
[isolated callback metadata repair](wk-20261013T140427Z-callback-metadata.md),
not isolated attribution of the current compiler context. Frozen recipe
`9e8defc5e94d` uses `loop-counts.so` SHA256 `7951c3e5ee86`.
Complete exit logs and their checksums are retained compressed. The readback
invokes zero additional compilers or KVM guests. Whole-image compilation,
own-body admission, closure and BusyBox deltas remain pending; emission
alone establishes no recovered admission.
