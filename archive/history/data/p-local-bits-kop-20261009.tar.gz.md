# Unlocked BTS/BTR64: saved host comparison

Raw run: `results/p-local-bits-kop-20261009.tar.gz` (2026-10-09, workstream P).
CSV pages preserve frozen source keys, build/lift/codegen commands, versions,
machine-operation comparisons, deltas, failures and WK handoff:
[1](p-local-bits-kop-20261009.tar.gz.001.csv),
[2](p-local-bits-kop-20261009.tar.gz.002.csv),
[3](p-local-bits-kop-20261009.tar.gz.003.csv).

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing unlocked local bit64 recipes for void BTS/BTR64 on shared words; retain signed offsets and immediate wrapping | No WK admission delta established here. 360 fewer assembly sites; 71 functions leave assembly, none enter | 60 host controls pass; baseline fails; [saved KVM differential](p-local-bits-kop-kvm-20261009.tar.gz.md) |

Core functions leaving assembly: `___d_drop`, `__free_pages_ok`,
`__page_cache_release`, `__pwq_activate_work`, `cpudl_clear`, `cpudl_set`,
`detach_if_pending`, `enqueue_timer`, `filemap_add_folio`,
`folio_add_file_rmap_ptes`, `folio_add_lru_vma`, `prep_compound_page`,
`reusable_anon_vma`, `xas_store`. Assembly departure is not stock admission.
Opcode comparisons: BTR64mi8 41→2, BTR64mr 76→4,
BTS64mi8 98→2 and BTS64mr 156→3.

The baseline leaves void `btsq` assembly in IR and fails its control;
previous compiler family codegen fails. Candidate host controls pass.
`wk-handoff.json` identifies historical `wk-20261009T121314Z`: its active
plugin predates this rule and fails the local-bit64 control, requiring the next
watch build. That handoff is not a measured WK gain.

Canonical IR/BTF/image identities are referenced by saved commands and
`unchanged-images.json`; no canonical bytes were copied. This is a saved host
diagnostic comparison, not a fresh compiler/KVM run or whole-kernel boot claim.
The extracts retain selected observations and artifact/ELF diagnostics, not
objects or full logs. Repeated identical diagnostics retain occurrence counts
and source coordinates, not repetition order. Reader revision 9 supersedes the
earlier bounded extraction in Git history; log occurrences are not independent
experiments.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `c380d44a`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
