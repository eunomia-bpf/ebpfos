# Bulk original-source ABI retention

| Rule / group | Size | Newly provided | Own-body admissions | Check |
|---|---:|---:|---|---|
| Original C addresses and typed prototypes retained before native optimization | 97 unavailable; 25 recovered across 16 units, covering 39 distinct BusyBox paths | 25 native entries; boundary 1,383→1,408 / 1,480 | Unmeasured; WK | Generic O2/Os/LTO ABI, shared-static, BTF and legacy controls; one registration-only KVM boot |

[Entry/reason CSV](native-body-retention-20261014.csv),
[count/boot CSV](native-body-retention-20261014-summary.csv),
[registration definition](native-body-retention-20261014.def).
All 16 original Linux source units remain byte-identical. Allocated typed
address records retain the original C interface; the existing resolver uses
that source prototype when final pahole drops a duplicate header FUNC.
Final BTF readback matches all 25 captured prototypes and kfunc tags.

KVM registers **1,549 IDs, return 0**, in an owned 240-second guest; it
completes in 8.54 seconds and is reclaimed by the host after requesting
power-off. No entry execution or differential, no verifier/budget change.
Four recovered interfaces still exceed five BPF arguments: `slab_alloc_node`,
`shmem_get_folio_gfp`, `inherit_task_group`, `va_alloc`.
The CSV lists all **72 unavailable** entries with overlapping reasons.
Registration availability does not establish caller admission or contract satisfaction.

WK next scoped image: `.build/p-native-body-retention-20261014/image`,
SHA256 `e70313e3d79ceb6da1d7460ab0dfe75384cd402a9cd51eb1f32caaafdbe36184`.
SC retains indirect target closure; V retains pointer/NULL/extent contracts.

Raw: `results/p-native-body-retention-20261014/` (compressed). It retains both
source-retention approaches, the first final-link FUNC failure, corrected
source capture/builds, metadata readback, generic host control failures and
corrections, and KVM serial/kernel output. Shared cleanup had deleted one
consumed checker object; it was rebuilt from the current pinned verifier
source, never replaced with the old base checker. Canonical IR/BTF/images
were reused in place. This native-image link is not another eBPF full batch.
