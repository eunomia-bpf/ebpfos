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

The corrected boot ran (job 1721, `20261125-will-ext4-native-held-stored-02`)
and the guest applied the restricted holder exactly as planned:

| quantity | planned | observed in the guest |
|---|---|---|
| sites / objects / names | 284 / 381 / 325 | 284 / 381 / 325 |
| programs kept | 381 | 381 |
| programs released from the holder | 461 | 461 |
| `bytes_jited` kept | 17,309,535 | 17,309,535 |
| `bytes_memlock` kept | 9,465,856 | 9,465,856 |
| holder RSS | — | 15,523,840 B (PID 15738) |
| holder FDs, `fdinfo` program ID match | 381 | 381, no error |
| policy updates | 10 | 10, all return code 0 |
| segments completed | 11 | 11 |
| detach after final rollback | 0 | return code 0, errno 0 |
| publication | 800 entries, 842 programs | 800 linked / 800 restored, 0 errors |

`policy` reads "stored-address set only; every other loaded program
released", `released_programs` 461, and `update-memory.jsonl` now exists in
the guest output (32 rows: the initial reading plus `segment-end`,
`before-update` and `after-update` at each of the 11 boundaries) with all 381
`held_program_refs` closed only at guest shutdown.

Guest memory, 2 GiB, same disks and workload:

| point | MemAvailable | Slab (all unreclaimable) | Unevictable |
|---|---:|---:|---:|
| before apps | 1,546,832 KiB | 10,032 KiB | 415,476 KiB |
| after loader (842 graphs published) | 87,380 KiB | — | 696,344 KiB |
| after apps, 461 released | 499,160 KiB | 608,964 KiB | 750,712 KiB |
| segment-end 10 (last boundary) | 6,796 KiB | — | — |

Releasing 461 of the 842 graphs leaves 608,964 KiB of unreclaimable slab
against 803,076 KiB in a whole-version holder boot (`native-held-01`), i.e.
about 194 MiB returned; the remainder is not proportional to the kept count
(381 programs at 9.5 MB memlock still sit on ~600 MB of slab, so most of it
is shared maps, BTF and allocator overhead rather than program text).

The boot failed: `segment-build-loop.rc` 2 with the controller at 0 and all
11 segments and 10 policy updates complete. Eight builds returned 0 and the
ninth's `cc1` was killed by the OOM killer
(`global_oom`, `task=cc1 pid=23130`, 108 MiB RSS, 4,684 free pages, 196,826
pages of unreclaimable slab, `MemAvailable` 6.8 MiB). It is the same failure
class as three of the five whole-version Native boots (`native-held-03/04/05`,
`cc1` killed in the libbpf build at the same `libbpf.o` step), and it appears
in none of the ten no-replacement control boots, which run 12 builds with
`Slab` 17,940 KiB. So the stored-address restriction returns about 194 MiB
but does not remove the build-loop OOM, and the failure is memory pressure
from the published graph set, not from the holder's 15 MB.

`20261125-will-ext4-native-held-stored-03` (job 1728) was started and
stopped at 22:12 UTC under the measurement rule that one boot is run once
(operator: "跑完一遍不允许跑第二遍, 除非我同意或者有 bug"). 1721 is this
arm's single result; its failure stays recorded above and its raw output
stays. The partial raw directory
`raw/driver-upgrade/20261125-will-ext4-native-held-stored-03` remains where
it is, unread, and the boot is not resubmitted.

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

## 4. Executed definitions per workload on this image, 2026-11-26

The counting arm for reviewer item 6/7 on the same final AOT image, run without
any rebuild: `experiments/perf/attribution/applications.py --sample
--interval 0.1 --duration 30 --warmup 5` for nginx, Redis and PostgreSQL (10
cycles each) and `experiments/perf/realtime/run.py --pilot-sample
ros2-load-pilot` for the ROS 2 dataflow (one arm). Each round goes through QMP
`info registers -a` after stopping every vCPU, so an idle vCPU is counted too.
Raw: `raw/attribution/20261125-will-executed-<app>-01/cycle*/aot/{rips.txt,executed-counts.json}`
and `raw/realtime/20261125-will-executed-ros2-02/pilot-aot/rips.txt`.

| workload | rounds | samples | distinct definitions | in definitions | image text outside census | no text symbol |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| nginx | 10 cycles | 13,048 | 495 | 7,634 | 4,497 | 917 |
| Redis | 10 cycles | 14,640 | 254 | 2,716 | 2,518 | 9,406 |
| PostgreSQL | 10 cycles | 14,640 | 200 | 10,862 | 2,583 | 1,195 |
| ROS 2 | 1 arm | 744 | 24 | 202 | 176 | 366 |

The ROS 2 arm first ran as job 1732 without sampling: `collect_ros2` accepted
`--pilot-sample` and never passed it to `execute`, so its `metrics.json` had
`commands_completed: true` and no RIPs. Job 1733 reran that one arm after the
flag was wired through. The Redis arm's 9,406 samples in no text symbol are
the redis-server user-space loop, which is why its definition count is the
lowest of the three server workloads per sample.

The three application arms' own `cycle*/aot/executed-counts.csv` agree with
this reader: union 495 / 254 / 200, and 614 distinct definitions across the
three, and the ROS 2 arm adds 1 more (`pollwake`) for 615 of the 31,692.

Sampling bias, stated beside the number: one round stops every vCPU to read
its registers, so a vCPU blocked on a spinlock is sampled in the waiting
state and the lock's own slow path is over-represented. In nginx cycle 1
`queued_spin_lock_slowpath` is 378 of the 712 in-definition samples (53.1%,
29.6% of all 1,276) and `default_idle` 47; the same run's 178 distinct
definitions are therefore not a frequency profile. That costs nothing for the
count, which is a set, but no per-function weight from this sampler is
reported.

Union with job 2303's 996 start addresses: 1,286 distinct entries, 1,165 of
them among the image's 31,692 definitions, i.e. 3.68% of the 31,691 that run
from boot. Lower bound: 30 s per workload.
