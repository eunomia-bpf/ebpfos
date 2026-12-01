# LOCK BTS/BTR64: saved guest differential

Raw run: `results/p-locked-bits-kop-kvm-20261009.tar.gz` (2026-10-09, workstream P).
[CSV](p-locked-bits-kop-kvm-20261009.tar.gz.001.csv) preserves `commands.json`,
`summary.json` and stock/verifier diagnostics; command labels include separate
native/eBPF KVM boots, canonical admission and the misaligned-word control.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing bit64 recipes for LOCK BTS/BTR64 register and immediate forms; image descriptor ABI | Whole-image gain not measured by this run; stock and canonical stock loads succeed | 1,024 native/eBPF KVM pairs, zero differences; deliberately misaligned 64-bit word rejected |

The recorded observations cover signed register bit-string offsets -256 through
255; immediate 255 wraps to bit 63. CF and inverted CF are observed together,
with void updates, all nine words and an unchanged outer-word digest, with and
without compiler memory clobbers. No helper alignment facts are supplied;
`late_memory` and `following_alignment` are false. Canonical image/BTF are
`/workspaces/canonical/20261006-2d3e88d9f/{image.bzImage,vmlinux.btf}`.
The failed control records `write_closure_driver` load `-EACCES`; its refusal is
retained separately from successful loads.

This is a sequential differential, not a concurrency proof or whole-kernel
boot/BusyBox result. Tool versions, arguments and image paths remain in the
CSV; no new execution is claimed. [Host comparison](p-locked-bits-kop-20261009.tar.gz.md).

The extracts retain selected observations and artifact/ELF diagnostics, not
objects, image bytes or full logs. Repeated identical diagnostics retain
occurrence counts and source coordinates, not repetition order. Reader revision
9 supersedes the earlier bounded extraction kept in Git history; log occurrences
and build artifacts are not independent executions.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `46879115`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
