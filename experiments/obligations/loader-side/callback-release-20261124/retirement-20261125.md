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

Boots 01 and 02 pass: controller return 0, 11 of 11 segments, and the
loader, build loop, pgbench and pg_amcheck all return 0, with no policy
update in any segment (`image_only_control` on all 11). Boot 01 throughput
per segment: HTTP selected mean 559 (CV 0.041), peer 560, Redis 201,
PostgreSQL 88. Boot 02 is lower on the same image and disks (HTTP 347/362,
Redis 112, PG 48), so the two boots differ by up to 1.6x with no component
change at all; a later policy arm's segment numbers are compared only within
its own boot.

## 3. AOT tiered (verified-first) replacement

The runtime plan relabelled from the normal-load census
(`raw/upstream-normal-verifier-20261124/ext4-aot-tiered`: 99 verified
requests, 743 trusted of 842) is its own package: the directory holds the
relabelled `image.tsv` and the census's `files.json`, which names the
runtime package's 1,688 object/frame/entry files. `image-link
--load-verified-tiers` makes the stock verifier decide each entry, and the
receipt records the actual `execution_tier`. Run
`20261125-will-ext4-aot-tiered-01`, job 1720. The census labels requests
only; the observed split comes from that receipt.

No claim is made here before the guest output exists.