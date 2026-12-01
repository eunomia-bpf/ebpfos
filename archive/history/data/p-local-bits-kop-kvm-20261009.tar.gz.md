# Unlocked BTS/BTR64: saved guest differential

Raw run: `results/p-local-bits-kop-kvm-20261009.tar.gz` (2026-10-09, workstream P).
[CSV](p-local-bits-kop-kvm-20261009.tar.gz.001.csv) preserves `commands.json`,
`summary.json` and stock/verifier diagnostics, including separate native/eBPF
KVM boots, canonical admission and the out-of-bounds control.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing local bit64 recipes for void unlocked BTS/BTR64 on shared words | No measured whole-image gain; stock and canonical stock loads succeed | 1,024 native/eBPF KVM pairs, zero differences, including actually unaligned words; bit offset 256 rejected |

Register offsets -256 through 255 and immediate wrapping are observed with
and without compiler clobbers. All nine aligned or actually unaligned words
are checked against scalar expectations, with untouched arrays and neighboring
bytes. No helper alignment facts are supplied; `late_memory` and
`following_alignment` are false. Canonical image/BTF are
`/workspaces/canonical/20261006-2d3e88d9f/{image.bzImage,vmlinux.btf}`.
The failed bounds control records `write_closure_driver` load `-EACCES`.

This is a sequential differential, not a concurrency proof or whole-kernel
boot/BusyBox result. Tool versions, arguments and image paths remain in the
CSV; no new execution is claimed. [Host comparison](p-local-bits-kop-20261009.tar.gz.md).

The extracts retain selected observations and artifact/ELF diagnostics, not
objects, image bytes or full logs. Repeated identical diagnostics retain
occurrence counts and source coordinates, not repetition order. Reader revision
9 supersedes the earlier bounded extraction kept in Git history; log occurrences
and build artifacts are not independent executions.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `e43cf1e5`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
