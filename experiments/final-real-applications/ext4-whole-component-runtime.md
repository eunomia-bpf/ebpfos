# Whole ext4 component published, run and restored in one boot: eleven boots

Question: does the entire ext4 component — 842 programs, 800 entry links and 36
operation tables — publish, keep workloads running and restore inside a single
running kernel, rather than only inside separate per-batch guests?

This is the runtime path of item 1. It reads the eleven boots that ran the
ext4 held-version comparison (`driver-upgrade/network.py`) and kept a
`result.json.gz`. No rebuild; the kernel and image are the frozen ones.

## Result

Every one of the eleven boots published and restored the whole component:

| boot | passed | controller rc | entries | operation tables | pub errors | restore errors | build-loop rc |
|---|---|---:|---:|---:|---:|---:|---:|
| ext4-aot-held-01 | yes | 0 | 800 | 36 | 0 | 0 | 0 |
| ext4-aot-held-02 | yes | 0 | 800 | 36 | 0 | 0 | 0 |
| ext4-aot-held-03 | yes | 0 | 800 | 36 | 0 | 0 | 0 |
| ext4-aot-held-07 | **no** | 2 | 800 | 36 | 0 | 0 | **2** |
| ext4-aot-held-08 | yes | 0 | 800 | 36 | 0 | 0 | 0 |
| ext4-native-held-01 | yes | 0 | 800 | 36 | 0 | 0 | 0 |
| ext4-native-held-02 | yes | 0 | 800 | 36 | 0 | 0 | 0 |
| ext4-native-held-03 | **no** | 2 | 800 | 36 | 0 | 0 | **2** |
| ext4-native-held-04 | **no** | 2 | 800 | 36 | 0 | 0 | **2** |
| ext4-native-held-05 | **no** | 2 | 800 | 36 | 0 | 0 | **2** |
| quiet-ext4-native-held-01 | yes | 0 | 800 | 36 | 0 | 0 | 0 |

Eleven of eleven, on both images, link 800 entries and 36 operation tables
with zero publication and zero restoration errors. Seven boots pass every
workload step. The four failures are one step each and the same step:
`segment-build-loop.rc = 2`, the in-guest libbpf compilation, while
`segment-loader.rc`, `segment-pgbench.rc` and `segment-pg-check.rc` all return
0 in those same boots. The kernel-side result is therefore identical in all
eleven; the failures are the workload's compiler step, not publication.

## What the passing quiet boot adds

`quiet-ext4-native-held-01` (job 1651) carried the full switch plan as well:
11 of 11 planned segments, 10 adjacent pairs, 0 guest-log parse errors, and
the per-segment ratios recorded in
[eval/quiet-host-20261124/ext4-within-boot.md](../../eval/quiet-host-20261124/ext4-within-boot.md).

The 842 loaded programs are reported `verified: 0, trusted: 842` in each
boot's receipt, with `execution_tier: trusted` on every copy — the tier the
publication path actually runs, whatever the per-definition verdict column
says. The controller records `component_loads: 1`, `policy_loads: 2`,
`operations: 36`, and `image_only_control: false`, so this is a real
replacement, not the control arm.

## The network component, for comparison

One virtio-net boot (`driver-upgrade/20261124-will-virtio-native-tiered-01`)
records the same shape: 96 entries and 6 operation tables from 21 verified and
80 trusted programs, zero publication and restoration errors, and 11 of 11
planned within-boot segments. So the single-boot whole-component path is not
specific to ext4, and the two components report the tier split their packages
have (ext4 all trusted at run time, virtio-net 21 verified).

## Limits

- Four boots fail one workload step (in-guest compilation). They are not
  counted as clean runs, and the failing step is named rather than hidden.
- Entry and operation counts are the loader's own receipt, not an
  independent recount of the 842 program definitions.
- The 842-program census behind `\Rfour*` is a different measurement
  (definitions that pass per function); this record is about the component
  publishing as a whole at run time, and the two numbers must not be
  conflated.
- Five of the eleven directories (aot-04/05/06/09/10) kept no
  `result.json.gz`; they are excluded rather than counted as failures, and
  their raw directories remain in place.