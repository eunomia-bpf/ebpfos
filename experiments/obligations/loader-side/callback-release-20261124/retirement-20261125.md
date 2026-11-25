# Retirement holder with the stored-address set, its control and the tiered AOT arm

Three runs, each once, on the frozen image (`edit-loop-native`,
`inputs/native.vmlinux`, `c6426300d8`), Native/base/packages unchanged.
No image, kernel, Native or component build. All three use the existing
within-boot segment window (10 switches, 11 x 30 s), the ext4 runtime package
and the same workload disks as the 2026-11-24 boots.

## 1. Holder keeps only programs a stored address can reach

`controller.py --stored-site-inventory <sites.csv> --stored-image-plan
<package>/image.tsv` selects the holder set by containing object, then by the
one plan row of that object. 31 definitions in the ext4 plan share a name
(`filemap_fault`, `filemap_map_pages`, `filemap_mkwrite`, …); all 842 rows
have distinct objects, so the object identifies the program and the name does
not.

Measured on the reviewed inputs before the boot:

| quantity | value |
|---|---|
| stored-address sites | 284 |
| distinct containing objects | 381, all in the plan, each loaded once |
| selected programs | 381 rows / 325 names / 187 table-only |
| released | 461 of the 842 loaded |
| selected `bytes_jited` | 17,309,535 |
| selected `bytes_memlock` | 9,465,856 |
| whole-version `bytes_jited` | 24,425,202 |
| whole-version `bytes_memlock` | 14,872,576 |

Replaying `retained_version_plan` over `will-20261124/native-held-1358`
`retention-plan.json` returns exactly the 381 program IDs that boot recorded
as providers of the 284 sites, so the selection reproduces the historical
holder's coverage without its 461 extra graphs.

First attempt `20261125-will-ext4-native-held-stored-01` (job 1707) never
reached the holder: `entry_segments` has its own `for selection in (0,1)`
policy loop, which made the module helper of that name an unbound local
there, and the controller died at `segment-control.py:286`
(`UnboundLocalError`) after publication. The helper is now
`holder_selection`; the boot is `20261125-will-ext4-native-held-stored-02`,
job 1721. The guest writes
`/output/retained-version.json` (`policy`,
`stored_address_selection`, `released_programs`, holder PID/FDs/RSS, unique
IDs and map IDs) and `update-memory.jsonl` (`MemAvailable` at each of the 11
segment boundaries). Post-rollback fdinfo and liveness are collected after
final rollback, as in the earlier boots.

## 2. Ten-boot control without component replacement

`--image-only-segments` stages the same package bytes and runs the same 11
windows while no experimental graph is loaded or published. Ten fresh boots,
runs `20261125-will-ext4-native-control-01..10`, jobs 1708–1717. Purpose: the
same workload on the same image without any component replacement, so the
five earlier Native failures (guest `cc1` OOM, HTTP continuity) can be read
against a no-replacement baseline. Planned counts are not results; each boot
reports its own return code, builds, OOM and HTTP/Redis continuity.

All ten boots pass (`will-20261124/no-replacement-controls-20261125.csv`):
controller return 0, 11 of 11 segments, loader/build-loop/pgbench/pg_amcheck
all 0, no policy update in any segment (`image_only_control` on all 11), and
no OOM line in the guest serial. Per-segment means, same image and disks, no
component loaded at all:

| boot | HTTP | Redis | PostgreSQL |
|---|---:|---:|---:|
| 1 | 559.5 | 201.4 | 87.7 |
| 2 | 354.4 | 112.1 | 48.2 |
| 3 | 598.2 | 240.4 | 97.0 |
| 4 | 515.9 | 193.5 | 79.7 |
| 5 | 697.9 | 271.6 | 109.4 |
| 6 | 578.5 | 206.6 | 87.1 |
| 7 | 703.5 | 283.9 | 105.2 |
| 8 | 614.7 | 207.1 | 88.2 |
| 9 | 707.2 | 264.7 | 103.1 |
| 10 | 588.1 | 211.3 | 88.9 |

Ten of ten boots pass with nothing replaced; the spread across them is
2.0x HTTP (354–707), 2.5x Redis (112–284) and 2.3x PostgreSQL (48–109). A
policy arm's per-segment numbers are therefore read only within its own boot,
and a difference between arms is not attributed to the component without a
same-boot comparison. No control boot shows an OOM or a failed workload
return code, so the earlier Native callback boots' HTTP closures and `cc1`
OOMs are not reproduced by the same workload on the same image when no
component is loaded; that is the baseline they are measured against.

## 3. AOT tiered (verified-first) replacement

The runtime plan relabelled from the normal-load census
(`raw/upstream-normal-verifier-20261124/ext4-aot-tiered`: 99 verified
requests, 743 trusted of 842) is its own package: the directory holds the
relabelled `image.tsv` and the census's `files.json`, which names the
runtime package's 1,688 object/frame/entry files. `image-link
--load-verified-tiers` makes the stock verifier decide each entry, and the
receipt records the actual `execution_tier`. The only difference from the
runtime package's plan is column 4: 842 `auto` become 743 `trusted` and 99
`verified`, every verified label on a row the census marked verified
(object/program/function bytes identical in all 842 rows). Run
`20261125-will-ext4-aot-tiered-01`, job 1720.

The boot passes: controller 0, 11 of 11 segments, loader/build-loop/pgbench/
pg_amcheck all 0, publication and restoration errors 0/0. The receipt records
what the kernel decided, per requested tier:

| quantity | value |
|---|---|
| entries linked / restored | 800 / 800 |
| programs loaded, verified / trusted | 99 / 743 |
| requested verified / trusted | 99 / 743 |
| function members, verified / trusted / native | 46 / 2254 / 0 |
| program loads, verified / trusted | 12,161 / 108,552 |
| load errors / refused / pipeline bugs | 0 / 0 / 0 |

So 99 requested verified programs were all admitted by the stock verifier and
loaded in the verified tier, 46 of them are distinct function members (the
rest are their aliases and private copies), and 1,417 functions carry more
than one copy. None were refused.

Segment means in this boot exceed the no-replacement spread's lower half
(HTTP 559 against the control's 354–707) and its adjacent-pair ratios
`upstream/image` sit near 1 (HTTP throughput 0.97, Redis 1.06, PG 1.05,
n = 10 each), i.e. the verified-first graph replaced the ext4 functions for
the whole window without a measurable throughput or p99 change beyond the
between-boot variation above. That is a within-boot statement only.