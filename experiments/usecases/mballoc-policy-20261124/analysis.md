# Per-file ext4 block-allocation policy (todo item 23 P1)

Current continuation result (2026-11-27): the one authorized ten-cell PostgreSQL cohort has been attempted. Four runner passes, one exported overlap/phase-integrity failure and five incomplete guests leave only two complete pairs; the prewritten five-pair keep decision is inconclusive. See [independent result review](pg-cohort-result-review.md) and the per-arm CSV.


Question: can one ext4 mballoc function be replaced by a policy version that
mainline cannot express, so that database relation files and log files in one
scope get their own preallocation windows while every other file and scope
keeps the original allocator? Mainline has only mount options (stripe=,
delalloc) and global sysfs tunables (mb_stream_req, mb_group_prealloc, ...);
no hook selects a window per file or per cgroup.

Status, 2026-11-25 00:45 UTC: version r3 (`ext4_mb_normalize_request-r3.c`,
producer 1564) passes the normal verifier in the native guest (1566) while
the original function does not. Its item 19 site review (1571) is open with
no failure. It has not been published or measured. The PostgreSQL guest arm
is prepared but not run: the wrapper and the exact commands are in the section
"PostgreSQL arm on the project-marked disk". Submission waits for free disk
above the 25 GB floor, so no TPS or fragmentation number exists.

## What was built

`ext4_mb_normalize_request.c` (r1) replaces the definition of
`ext4_mb_normalize_request` in fs/ext4/mballoc.c at c6426300d8. The function
is an image component (export image.tsv row object-0_25317.o). The early
returns, the size-class prediction, the tiny-group clamp, the EXT_MAX_BLOCKS
clamp, neighbour trimming, ext4_mb_pa_adjust_overlap, the BUG checks and the
merge goals are the original text. One block follows the size-class
prediction:

- Scope: the existing per-cgroup publication (`bind(scope='cgroup')` in
  runtime/link/component_version.py) selects the callers that run it.
- File class: the inode's ext4 project ID (`EXT4_I(inode)->i_projid`), set
  once per directory with `chattr +P -p N` and inherited by new files.
  Mainline mballoc never reads it.
- Project 1, relation files: the window grows to whole units that start on a
  unit boundary. The unit is 16 MiB rounded up to a multiple of `s_stripe`,
  so the goal length is a stripe multiple and the regular allocator takes its
  stripe-aligned scan. A slowly growing relation gets one large contiguous
  preallocation instead of the 16 KiB..8 MiB size-class windows.
- Project 2, log files: the window is the whole 16 MiB segment containing the
  request; one WAL segment maps to one preallocation.
- Every other file: the original window.

The new window contains the original window, which contains the request; all
later clamps are original code, so the request stays inside a window of at
most one group.

`ext4_mb_normalize_request-r2.c` is the same policy with checked pointers:
`ac->ac_sb`, `ac->ac_inode`, `EXT4_SB(sb)` and `sbi->s_es` are read once,
null-checked (a missing one returns with the request unnormalized; the
allocator always supplies them), and the checked locals replace every later
`ac->ac_sb`/`ac->ac_inode` use, including EXT4_BLOCKS_PER_GROUP. Policy and
arithmetic are unchanged.

`prepare.py` is the uc2 adapter
(experiments/usecases/uc2-agent-self-change/will-agent-20261124/prepare.py)
with this directory's root depth, this target's defaults and a
`--definition` option. It splices one definition into a flat copy of
mballoc.c and runs the existing producer (runtime.link.source_proposal,
tools.aot.bind_koperations, runtime.link.image). No image, kernel or Native
build. site-config.json, site-config-r2.json and site-config-r3.json are the
item 19 replay inputs (original + candidate).

## Producer and item 19

| Step | Job | Result |
|---|---|---|
| Producer r1 | 1536 | returncode 0 in 15 s, one component entry; package raw/mballoc-policy-20261124/package |
| Item 19 replay, original + r1 (native guest, verify-only, 6144 MiB, 4 vCPU) | 1538 | returncode 0 |
| Item 19 site review r1 | 1539 | original rejected, r1 rejected |
| Producer r2 | 1542 | returncode 0, one component entry; package raw/mballoc-policy-r2-20261124/package |
| Item 19 replay, original + r2 | 1544 | returncode 0 (waited about 20 min for the host memory reserve) |
| Item 19 site review r2 | 1567 | original rejected, r2 rejected |
| Producer r3 | 1564 | returncode 0, one component entry; package raw/mballoc-policy-r3-20261124/package |
| Item 19 replay, original + r3 | 1566 | returncode 0 |
| Item 19 site review r3 | 1571 | original rejected; r3 normal verified, site verdict open |

Both the original function and r1 are refused by the normal verifier at
instruction 6 with the same message, `R5 invalid mem access 'ptr_or_null_'`
(load error -13, first_error_class pointer_provenance): `ac->ac_sb` loads as
`ptr_or_null_super_block`, and the original's first statement,
`EXT4_SB(ac->ac_sb)`, dereferences it unchecked. The refusal lies in code
the policy did not touch. It says nothing about the policy, and it means the
original has no normal acceptance to compare against. r1 can therefore load
only in the trusted tier. r2 exists to move past this refusal without
changing the verifier, compiler or image.

r2 passes the first refusal and is refused at instruction 176 (110
instructions processed): `R6 invalid mem access 'ptr_or_null_'`. The inlined
ext4_mb_pa_adjust_overlap reloads `ac->ac_inode`, which is again
`ptr_or_null_inode`, and dereferences it after `_raw_read_lock`.

`ext4_mb_normalize_request-r3.c` adds two private always-inline copies,
ext4_mb_policy_assert_overlap and ext4_mb_policy_adjust_overlap, whose
bodies are the original helpers with the checked inode and sb info passed
in instead of reloaded. The null checks now precede the locality-group
branch, which applies ext4_mb_normalize_group_request's two statements to
the checked sb info. Policy, clamps and rb-tree walks are unchanged.

r3 is accepted by the normal verifier: load error 0, 2,931 instructions
processed, 281 states, 95.5 ms, stack 88 bytes. The original is still
refused at instruction 6. The item 19 site review reports r3 open, with no
failure and 358 pending obligations: 308 coverage, 43 site, 6 write_set
and 1 original_verifier. The last one is the original's missing normal
acceptance, so no original-site inheritance verdict can be given. That is
the same state as USECASE's verified/open versions. versions.csv lists all
three versions. Evidence: producer-1536/, producer-1542/, producer-1564/,
site-review-1538/, site-review-1544/, site-review-1566/ (each has the review,
both verifier logs, the replay record and the queue receipts).

## What the policy changes (source reading, 4 KiB blocks)

Files under the 64 KiB stream threshold use locality-group preallocation and
return before this block, so they are unchanged in every class.

| Inode-PA request | Original window | Project 1 (no stripe) | Project 2 |
|---|---|---|---|
| file 100 KiB | 128 KiB at 0 | 16 MiB at 0 | 16 MiB at 0 |
| file 3 MiB | 2 MiB, 2 MiB-aligned | 16 MiB, 16 MiB-aligned | same as project 1 |
| file 6 MiB | 4 MiB, 4 MiB-aligned | 16 MiB, 16 MiB-aligned | same |
| file 100 MiB, request up to 8 MiB | 8 MiB, 8 MiB-aligned | 16 MiB, 16 MiB-aligned | same |
| request over 8 MiB | the request itself | covering 16 MiB units | covering 16 MiB units |

With a stripe, project 1's unit becomes a stripe multiple (s_stripe 384
blocks gives 4,224 blocks, 16.5 MiB) and project 2's stays 16 MiB.
__ext4_mb_scan_group takes ext4_mb_scan_aligned at CR_GOAL_LEN_FAST and
CR_BEST_AVAIL_LEN only when the goal length is a stripe multiple, so only
project 1 requests in the published scope get the stripe-aligned search.
These are source-reading consequences, not measurements.

## Guest arm: prepared, not run

Not run in this window. Three facts from the existing runner
(experiments/usecases/uc1-specialized/application_cases.py) block a direct
reuse:

1. Its PostgreSQL data directory is /tmp/pg/data on the initramfs root, so
   the existing database arm never reaches ext4 or mballoc. The
   --service-data-disk ext4 disk (/dev/vda at /service-data) is used only
   for nginx paths, and it is attached with snapshot=on, so the host cannot
   read its extents after the run.
2. The guest busybox (1.36.1) has no chattr, and the guest has no filefrag
   or e2freefrag, so project IDs cannot be set and extents cannot be counted
   inside the guest.
3. A scoped publication goes to /sys/fs/cgroup/case4-database through
   image-link --cgroup; a second PostgreSQL in /sys/fs/cgroup/peer is the
   original-allocator control.

Prepared request, in order:
- Host, done: prepare-disk.sh built
  raw/mballoc-policy-20261124/pg-project.ext4 (8 GiB sparse, 69 MB used;
  features include project and metadata_csum; RAID stride and stripe width
  512 blocks). Directories policy-rel and original-rel carry project 1,
  policy-wal and original-wal project 2, all with PROJINHERIT (flags
  0x20080000); e2fsck -fn is clean (prepare-disk.log). Both arms carry the
  same marks, so only the publication cgroup differs. Ownership for the
  guest server user is set by the controller (busybox chown).
- Guest controller (--workload-controller, files via --workload-files):
  initdb -X <arm>-wal for both clusters, CREATE TABLESPACE on <arm>-rel,
  start the policy cluster in case4-database after image-link publishes the
  r2 package there and the original cluster in peer, then run
  `pgbench -i --tablespace --index-tablespace` and a long concurrent
  `pgbench -T` on both, publish/withdraw the version once mid-run, and
  record TPS and pg_amcheck for both.
- Extent counts: a small FIEMAP counter (or filefrag) in the guest over both
  tablespaces and WAL directories plus e2freefrag, or the disk attached
  without snapshot so the host runs filefrag/e2freefrag afterwards. Each
  needs a runner change outside this directory.
- Tier: r3 is the version to publish (normal verified, site open); r1 and
  r2 can load only as trusted.

## PostgreSQL arm on the project-marked disk (wrapper, 2026-11-25)

The shared runner stays unchanged. `pg_ext4_arm.py` imports
experiments/usecases/uc1-specialized/application_cases.py as it is and wraps
`experiments.perf.realtime.run.execute` for the one boot it starts:

- it copies prepare-disk.sh's image to a fresh sparse file per boot and
  passes it as --service-data-disk;
- it removes `snapshot=on` from that drive only, so the host can read the
  image after the guest exits;
- after the runner's `/service-data` mount it creates `<arm>-rel/data` and
  `<arm>-wal/pg_wal` (owned by uid/gid 1000, the postgres account the
  database script creates) and links /tmp/pg/data to the data directory;
- it rewrites the database script's `initdb -` to `initdb -X <arm>-wal/pg_wal -`,
  so relation files inherit project 1 and WAL segments project 2;
- it records the arm, drive and patched scripts in the run directory
  (mballoc-arm.json, mballoc-guest-script.sh, mballoc-database-midrun.sh).

The runner's prepare action with these arguments passed its shell syntax
preview (raw/usecase-applications/20261125-mballoc-pg-preview-policy). A
second invocation replaced the guest launcher with a stub that records its
arguments and starts nothing (raw/usecase-applications/
20261125-mballoc-pg-preview-stub): the drive was
`if=virtio,format=raw,file=<copy>` without snapshot, launch.sh gained the
three relocation lines after the mount, the guest's case4-database.sh ran
`initdb -X /service-data/policy-wal/pg_wal -L ... -D /tmp/pg/data`, and the
publication line was `image-link --jit-metadata --load-verified-tiers
/switch/image.tsv` with no --cgroup (global). The
runner itself places PostgreSQL in /sys/fs/cgroup/case4-database, runs
`pgbench -i -s1`, a 5 s warmup and the timed `pgbench -c16 -j4 -T30`, and
for the policy arm publishes r3 globally (`image-link --load-verified-tiers
/switch/image.tsv`, no --cgroup) after warmup and withdraws it after the
clients. Allocations during that window, including flusher writeback, run
r3; initdb and the pgbench -i load run before publication.

`measure.py` reads an image read-only with debugfs (`ls -p`, `ex -l` leaf
extents per file under <arm>-rel/data/base, global and <arm>-wal/pg_wal) and
e2freefrag. `run-arms.sh` runs both arms in one queue job, one guest at a
time: the original function first, then r3 published globally. Each arm gets
its own image copy under raw/mballoc-policy-pg-20261125.

Exact commands:

    cd /workspaces/repository && python3 -m tools.jobs submit --kvm --lane assistant-MBALLOC --cwd /workspaces/repository --memory-gib 4 -- sh experiments/usecases/mballoc-policy-20261124/run-arms.sh
    pueue -c /workspaces/store/queue/pueue.yml start <job>

Results land in raw/mballoc-policy-pg-20261125/{status.txt, <arm>.runner.log,
<arm>-extents/{extents.csv,summary.json,e2freefrag.txt}} and pgbench TPS in
raw/usecase-applications/20261125-mballoc-pg-<arm>/run/database.txt.

Run state at the 00:45 UTC start deadline: not submitted. From 00:16 to
00:40 UTC, free space on /workspaces fell from 23,789 to 22,255 MiB (24.9 to
23.3 GB), below the 25 GB floor, because other lanes' jobs were writing. It
rose above the floor once, to 23,891 MiB at 00:25, and the run's image copies
and output (a few hundred MB) would have taken it back under. quiet.lock was
absent and 20-23 GiB of memory was available. The job (both arms, about two
guest boots of at most 600 s each) can be submitted with the two commands
above once free space allows. No TPS or extent number exists yet.

## Remaining

- Guest arm: run-arms.sh (above) replaces the controller plan: two boots,
  original and r3 global, on writable copies of the marked image. A
  cgroup-scoped boot (r3 bound to case4-database) can follow. A longer or
  larger pgbench, so relations grow while r3 is live, needs a wrapper
  option; the runner's own workload is used unchanged.
- Writeback context: delayed allocation also runs in flusher kworkers,
  which are outside the published cgroup and keep the original window. The
  scope covers allocations made in PostgreSQL's own fsync and
  sync_file_range calls. A global publication with the project ID as the
  only key would cover both.
- Item 19: 358 open obligations; original-site comparison is unavailable
  while the original function has no normal acceptance.

## r4 and the first PostgreSQL arms (coordinator, 2026-11-25)

- Job 1599/1600 (r3 arms, raw kept as raw/mballoc-policy-pg-20261125-1599-runner-syntax-error and raw/mballoc-policy-pg-20261125): 1599 met a transient syntax error in the shared runner (fixed upstream in 6c43a4d535); in 1600 the guest refused to mount the project-feature image: "EXT4-fs (vda): The kernel was not built with CONFIG_QUOTA and CONFIG_QFMT_V2", launch.rc 255. The frozen configuration lacks CONFIG_QUOTA, so ext4 project IDs stay unavailable on these images.
- r4 (`ext4_mb_normalize_request-r4.c`, dc653e335c) keeps r3's policy and selects the file class from two inheritable inode flags: EXT4_NODUMP_FL for relation files, EXT4_UNRM_FL for WAL files. ext4 carries both from a directory to new files (EXT4_FL_INHERITED); neither drives kernel behaviour in fs/ext4 (UNRM appears only in its definition; NODUMP only in the attribute report). `prepare-disk-flags.sh` builds raw/mballoc-policy-20261124/pg-flags.ext4 without the project and quota features (features: has_journal ext_attr resize_inode dir_index filetype extent 64bit flex_bg sparse_super large_file huge_file dir_nlink extra_isize metadata_csum; RAID stride and stripe width 512), relation directories flags 0x80040, WAL directories 0x80002.
- Producer 1607: returncode 0, package raw/mballoc-policy-r4-20261125/package. Item 19 replay and site review for r4: pending.
- Arms 1608 (`run-arms-r4.sh`, raw/mballoc-policy-pg-r4-20261125): the original arm completes (runner rc 0); PostgreSQL's data directory sits in original-rel/data and its WAL in original-wal. The runner's database workload is small: every relation file is at most 8 KiB, so no relation file exceeds 64 KiB; two WAL segments of 16 MiB hold one extent each. The policy arm boots, publishes r4 globally (launch.rc 0, publication.rc 0) and the runner then rejects the window ("publication did not overlap all continuing clients; raw retained").
- Next: a guest controller through the runner's existing `--workload-controller` that loads pgbench at a scale that grows relation files well past the 16 MiB unit (for example -s 30 into the relation tablespace), runs a long concurrent pgbench with the version published for the whole run, withdraws it, and leaves the image for the host measurement; then the item 19 review of r4.

## r4b arms: version held from before the services, pgbench scale 16 (coordinator, 2026-11-25 01:25-01:40 UTC)

Jobs 1611 (original arm) and 1613 (policy arm rerun; the first policy attempt in 1611 stopped in the wrapper because `--scope-from-start` moves the services script into scoped-services.sh, and is kept as raw/mballoc-policy-pg-r4b-20261125/failed-mount-1611-*). `pg_ext4_arm.py` now patches the mount in that file and takes `--pgbench-scale`/`--pgbench-seconds`; `run-arms-r4b.sh` passes scale 16 and 60 s. `measure.py` now reads with `debugfs -c` (the guest stops before the journal checkpoint, so plain debugfs refuses the bitmap checksum) and parses debugfs's `040700`/`100600` modes and size-less directory lines; before this fix it listed only the top-level `global` files. A journal replay with e2fsck on a copy (original-replayed.ext4) lost the base/5 directory content, so the measurements below read the guest's images directly.

| Arm | Relation files > 64 KiB | Relation extents (max per file) | WAL segments / extents | pgbench TPS (60 s) |
|---|---:|---:|---:|---:|
| original, 1611 | 54 | 108 (44) | 16 / 18 | 1,311.29 |
| r4 global from start, 1613 | 55 | 111 (47) | 16 / 16 | 1,365.08 |

Both images carry the class flags as intended: the 218 MB pgbench_accounts file has flags 0x80040 (NODUMP), WAL segments 0x80002 (UNRM). The policy receipt records one linked entry, one restored entry and one loaded program in the trusted tier (verified 0), despite `--load-verified-tiers`. The upstream BPF counter of that program (id 7) stays at run_cnt 0 over the whole run; eBPFOS calls JIT text directly, which bypasses the counter, so this number neither confirms nor refutes execution. The runner's summary rejects the policy window ("publication did not overlap all continuing clients"); raw is retained.

Reading: single boots on a quiet host (load below 3); the relation layout is essentially unchanged and WAL segments each take one extent under r4. Execution of r4's body is unconfirmed. Next: a JIT entry witness for ext4_mb_normalize_request in the policy arm (the runner's existing hardware-observation path), the verified-tier load explained, and a growth workload during the published window (relation files extended while the version runs), with paired repetitions.

## Execution witness 1657 (coordinator, 2026-11-25 10:10-10:45 UTC)

Untimed boot with r4 held globally from before the services, `--jit-witness --witness-function ext4_mb_normalize_request` (task `postgres`), pgbench scale 16, `run-witness-r4.sh`, raw raw/mballoc-policy-r4-witness-20261125 and raw/usecase-applications/20261125-mballoc-r4-witness. Result: `witness.json` is an empty list, so no entry hit was recorded; the runner's summary rejects the window again ("publication did not overlap all continuing clients"); `switch-observations.json` lists the three `*-clients-started.snapshot` files as missing and every client inactive at `midrun`; the receipt again records one trusted program and zero verified despite `--load-verified-tiers`.

Named defects, which permit one rerun after they are fixed (operator 2026-11-25: "跑完一遍不允许跑第二遍, 除非我同意或者有 bug"):
1. With `--scope-from-start --switch-global` the switch runner takes no clients-started snapshot and its overlap check rejects every window (1608, 1613, 1657).
2. The JIT witness records nothing for ext4_mb_normalize_request in that mode; whether the observation armed is unrecorded.
3. `--load-verified-tiers` loads r4 in the trusted tier although r3, of the same structure, passed the normal verifier in the item 19 replay (1566).
Handed to USECASE, which owns the application runner.

## Runner defect 3 is a verifier rejection, not a load-path defect (USECASE, 2026-11-25)

`--load-verified-tiers` did request the verified tier for r4. The witness
receipt keeps the attempt: `verified_error: -13` with the verifier's own log,

    R12 is ptr_inode invalid negative access: off=-144

followed by `trusted kernel tier: no resident native target; no entry binding`.
The entry is `auto` in `package/image.tsv`, so the loader tried verified first
and kept trusted only because the proof failed. The receipt's `flags: 3072`
(0x800|0x400) is the fallback's trusted flag, and `loaded_programs` reads the
kernel's answer, so `trusted 1 / verified 0` is a true measurement of what ran.

The same `off=-144` rejection already appears for dated ext4 functions in
`experiments/measure/rungs/03-filesystems/2026-11-21/stages/verification-001.csv`
(ext4_clear_blocks, ext4_clu_mapped, ext4_delete_entry, ext4_dio_alignment),
i.e. a known `ext4_inode_info` field-offset limit in the verifier, not a runner
path. Defect 3 is therefore retired as named: r4 loads trusted because the
verified proof is rejected, and the record says so. What still needs the rerun
is defects 1 and 2, fixed in 9279668fdb.

## The original arm, measured (job 1670, USECASE 2026-11-25)

The original arm ran to completion: `original runner rc=0`, `original measure
rc=0`. With defect 1 fixed, `switch-observations` reports
`missing_client_snapshots: []` and all three clients active in
`clients-started`, `midrun` and `after-withdraw`.

| Arm | nginx req/s | nginx p99 | redis.get | PG TPS | PG p99 |
|---|---:|---:|---:|---:|---:|
| original (upstream ext4) | 11541.43 | 1030.00 ms | 13564.66 | 1183.66 | 45.10 ms |

Extent layout after the workload (`original-extents/summary.json`):

| class | files > 64k | extents | max extents | bytes |
|---|---:|---:|---:|---:|
| relation | 56 | 106 | 41 | 270,434,216 |
| wal | 15 | 19 | 2 | 251,658,240 |
| all files | 989 | | | |

These are the baseline the policy arm (job 1675) is compared against. The
policy arm's earlier attempt (1670, same job) failed on runner defects 4 and 5,
not on anything ext4 did; see the section above.

### Which runner defects each arm exercised

- **1** (missing client snapshots) and **2** (witness recorded no hit): both
  arms, fixed in `9279668fdb`.
- **4** (`midrun` taken before the release) and **5** (hold run twice): the
  package arm only. The original arm publishes no package, so `image-link` is
  never involved, the hold is never inserted, and neither defect can reach it.
  That is why the original arm's single run is valid and was not repeated.

## The policy does move the extent layout (job 1675, measured)

Job 1675's live window was cut short by runner defect 6 (below), so its
throughput numbers are not usable. Its **extent measurement is valid**
(`measure rc=0`; `measure.py` reads the disk the guest wrote, independent of
the guest's own exit status):

| class | arm | files > 64k | extents | max extents |
|---|---|---:|---:|---:|
| relation | original | 56 | 106 | 41 |
| relation | **policy** | **52** | **68** | **15** |
| wal | original | 15 | 19 | 2 |
| wal | **policy** | **13** | **13** | **1** |

The policy entry (`ext4_mb_normalize_request`) cuts relation extents by 36%
(106 → 68) and the worst fragmented file from 41 extents to 15, and WAL extents
by 32% (19 → 13) with no file above 1 extent. That is the mechanism working:
the same workload, the same template, only the published function changed.

Its throughput must come from a clean run (job 1680), because 1675's window
was aborted:

## Runner defect 6: a diagnostic probe aborted the live window (USECASE, 2026-11-25)

`case4-snapshot.sh` ends each phase by running `case4-integrity.sh`, and a
nonzero exit there returned to a hold that runs under `set -eu`. At
`before-withdraw` the HTTP probe got `Connection refused` (nginx's listeners
were still open in the same phase's snapshot, and the nginx benchmark recorded
`connect 0` errors) and the hold aborted:

- nginx served 155,138 requests instead of ~350,000 (r2 5159 req/s against the
  original arm's 11541);
- pgbench wrote only its version line - no `tps`, no `done`;
- `publication.rc` was 1, so `summarize_switch_workload` raised before writing
  `switch-metrics.json`.

The probe is a diagnostic: its code is recorded in `<phase>.integrity-rc` and
read later by `switch_summarize`. It must not drive control flow. Fixed with
`|| :`, so the phase still records the verdict and the window keeps running.
The integrity verdict itself is still reported honestly - 1675 records
`before-withdraw` and `after-withdraw` as 1.

## The policy arm, clean run (job 1680) — the result

`policy-r4 runner rc=0`, `policy-r4 measure rc=0`. All five phases report
every client active (`missing_client_snapshots: []`) and all five integrity
checks are 0; pgbench recorded `failed transactions 0`. One entry published
as trusted, linked 1 / restored 1.

| measure | original (1670) | policy (1680) | change |
|---|---:|---:|---:|
| relation extents | 106 | **68** | -35.8% |
| relation max extents | 41 | **15** | -63.4% |
| relation files > 64k | 56 | 52 | -7.1% |
| WAL extents | 19 | **13** | -31.6% |
| WAL max extents | 2 | **1** | -50.0% |
| nginx req/s | 11541.43 | 15231.44 | +32.0% |
| nginx p99 | 1030.00 ms | **328.66 ms** | -68.1% |
| PostgreSQL TPS | 1183.66 | 1207.64 | +2.0% |
| PostgreSQL p99 | 45.09 ms | 40.08 ms | -11.1% |
| redis GET ops/s | 13564.66 | 36324.01 | +167.8% |
| redis GET p99 | 7.28 ms | 2.62 ms | -64.0% |
| redis SET ops/s | 9268.70 | 13382.58 | +44.4% |
| redis SET p99 | 19.12 ms | 15.11 ms | -21.0% |

**The extents are the result.** Same template disk, same workload, same guest
memory; only the published `ext4_mb_normalize_request` differs, and both clean
runs that measured a policy arm (1675 and 1680) produce the same layout
(68/15 and 13/1), against the original arm's 106/41 and 19/2. Two independent
runs landing on the same numbers is what rules out a fluke in the measurement.

**The throughput is reported, not attributed.** Host load differs sharply
between the two arms and was not controlled (the operator retired the quiet-host
requirement on 2026-11-25 10:10): the original arm recorded
`host_load1_max 10.27` and `host_vcpu_runqueue_wait_ms 139347.6`, the policy arm
`6.97` and `114.7`. A runqueue-wait difference of three orders of magnitude is
enough to explain a 32% nginx and 168% redis shift on its own, so those columns
are what the two single boots measured, not a claim that the ext4 policy made
redis faster.

### Its witness says it missed the hit — a recording defect, not a policy failure

`witness.json` for 1680 holds one row with `inside_jit`, `hardware_hit` and
`at_armed_address` all **false**; the row's `stop_packet` is `T02thread:01`
(a guest interrupt), not the `T05`/`S05` breakpoint stop, and its register
dump is a user-context one (`gs_base 0`, RIP `0x556d47420376`). Jobs 1670 and
1675's policy arm on the same invocation recorded `hardware_hit true`, the
`T05` stop, and a RIP inside `0xffffffffa0001000..+4096`.

So the arm in force is proven twice over - by 1675's witness hit and by the
identical extent change in both runs - while this run's witness lost the
breakpoint to an interrupt that arrived first. Recorded as observed; the run is
not repeated, because the operator's one-run rule is about results and this run
gave a complete, internally consistent one.

## PostgreSQL paired performance continuation (VERIFY, 2026-11-27)

The new [cohort plan](pg-cohort-plan.md) fixes one five-pair cohort before
timing: scale 200, 16 clients, four workers, 60 seconds, one heap scan of
the larger-than-guest-memory accounts table, same guest paths and placement.
The existing r4 package and marked template are reused. Sequential scan and
TPS each use median paired benefit greater than zero plus existing integrity
and publication/restoration checks. This continuation adds paired performance
evidence to the earlier extent result; it does not rerun those old arms.
Results are pending. Kernel, image, Native, settings outside this explicitly
assigned workload, admission rules and paper files retain their state.

### Submitted cohort 2014

Source/plan commit 7f8fd41750 was pushed before submission. Ten actual guest
script preparations returned zero (pg-cohort-preparation.txt); each database
script contains one scan and the fixed scale200/16clients/4workers/T60 workload.
The existing psql client and 67 dependency files are available (absent0).
Job **2014**, selected request
/workspaces/store/queue/job-2014/trials/1795771587381066941/request.json,
is the one cohort. Its command, VERIFY lane, kvm group and 8GiB memory
reference were read from the queue-selected request, not a guessed job folder.
The inherited address-space limit is 12GiB. The first original-arm adapter
and its QEMU process are running; no completed pair or keep decision is
claimed. No make/compiler command runs in this workload (CC/LD/AR0/0/0 in
preparation); actual worker outputs and integrity remain to be collected.
No repeat of the earlier 1670/1680/1993/2003 experiments was submitted.

### Job2014 preparation failure

The cohort stopped before any timed arm. Control launch.rc124 came from the
existing warm-ready 6000 x 0.05s loop, while scale200 pgbench had inserted
20,000,000 rows in 289.42s and was creating primary keys. The exception about
missing publication.rc is downstream of that setup exit. Archive export0
does not make the arm valid; scan/TPS/integrity/publication remain missing.
A GFP_ATOMIC order1 page-allocation warning is retained; the exported log
contains no OOM kill. Full guest output/serial, scripts and queue receipt
are retained in pg-cohort-failed-2014. No performance inference is made.
The named repair uses event readiness in this profile and continues the
original five-pair plan with fresh readyfix raw names, keeping the failed disk.

### Repaired continuation submitted as 2017

Readiness repair b44de15718 was committed/pushed before all ten script
preparations returned zero. The actual control script and candidate
scoped-services script both wait for the original warm-ready event.
The same five-pair cohort continues as **2017**, selected request
/workspaces/store/queue/job-2017/trials/1795772156260519989/request.json.
Queue-selected command/lane/group are the intended script/VERIFY/kvm, with
8GiB memory reference and the same 12GiB address-space limit. Results remain
pending. Job2014's failed setup and disk are retained; no measured arm was
excluded or repeated and no second performance cohort was introduced.

### Job2017: two pairs retained; remaining arms continue

Job2017 ended rc1 after four complete arms (pairs00/01), then an incomplete
pair02 original guest. All four complete launches/pg_amcheck/client/worker
statuses were zero and the two exported candidate receipts each record
trusted1/verified0, linked/restored1/1 and zero publication/restoration errors.

| pair | original scan ms | r4 scan ms | original TPS | r4 TPS |
|---|---:|---:|---:|---:|
| 00 | 1882.502 | 1978.911 | 390.726374 | 459.457596 |
| 01 | 1907.081 | 1837.516 | 84.583208 | 271.546134 |

All four heap sizes are 2,685,902,848B, above MemTotal2,039,824KiB
(2,088,779,776B). EXPLAIN records Parallel Seq Scan, two workers plus leader.
Paired scan benefits (original-r4) are -96.409/+69.565ms; TPS benefits
(r4-original) are +68.731222/+186.962926. These are two observed pairs,
not the five-pair keep decision. Host load/runqueue and service tails remain
in pg-cohort-arms.csv and the full archives under pg-cohort-2017. The host
recorder's marker window begins after the scan; its values describe the
client window, not a direct scan-window contention measurement.

Pair02 original printed SCAN_START, SCAN_DONE and CASE_REALTIME_START,
then the host console-idle watchdog ended it after600s. It has no final guest
archive, scan output, TPS, integrity or publication status. The exact image,
disk, scripts and serial are retained; no matching completed exporter receipt
was found for its disk. This does not establish an application failure cause
or an observation-tool defect. The failed arm remains explicit in the CSV.

The script can resume after an explicitly named attempted arm. Resume after
02-original runs only the five unstarted original-plan arms; none of the
four completed arms or the failed timed arm is repeated. Same workload,
paths, placement, diagnostic settings and keep rules. The cohort remains
incomplete for paired judgment unless a valid fifth-pair observation exists.

Actual candidate scripts use an outer database-cgroup publication through
initialization and scan, then a nested global publication during the client
window. The final exported1/1 receipt is retained as exported; it does not
separately reconstruct both nested transactions. Earlier wording that called
the whole startup globally published was imprecise. No binding mechanism or
measurement is changed by this clarification.

Continuation2033 uses source6f6617fe1c and the explicit resume argument
02-original. The queue-selected request is
/workspaces/store/queue/job-2033/trials/1795775039404835346/request.json
(VERIFY/kvm/8GiB reference, same12GiB AS). It selects only02-r4,03-r4,
03-original,04-original,04-r4. No completed or failed timed arm is repeated.
The four complete raw results and failed02-original are committed6f6617fe1c.

### Job2033: pair02 candidate retained with overlap rejection

Job2033 ended rc1 after02-r4. This guest fully exported with launch0, scan
3971.810ms, TPS601.147663, zero pgbench transaction failures and pg_amcheck0.
All client/worker return codes are zero; exported publication/restoration
1/1, errors0, trusted1/verified0. Its exact raw evidence is in pg-cohort-2033.
The existing runner rejected overlap because after-withdraw marks nginx
inactive while Redis and PostgreSQL remain active; clients-started/midrun
show all three active. The CSV retains overlap_rejected and the raw metrics,
not a successful paired observation. Pair02 original still lacks final data.

The nginx client ran353.39..383.52s, PostgreSQL353.37..413.73s and Redis
353.41..977.77s; Redis completed0 despite its624.36s elapsed window. These
records explain why a silent long client can exceed600s, but do not establish
what happened inside the earlier incomplete control. No arm is repeated and
no watchdog, overlap condition, publication path or benchmark setting changes.

Four original-plan arms remain unstarted. The existing cohort driver now
records a failed arm and continues to the next, returning failure after the
remaining matrix instead of stopping immediately. Resume after02-r4 selects
only03-r4,03-original,04-original,04-r4. This orchestration repair changes no
measurement or admission rule; every failed outcome remains in the report.

Final-unstarted continuation2034 selects
/workspaces/store/queue/job-2034/trials/1795776168123888410/request.json,
verified VERIFY/kvm/8GiB reference and12GiB AS, source b77dae3acb. The explicit
02-r4 resume argument selects exactly the four unstarted03/04 cells.
No earlier attempted arm is rerun. Results and final review remain pending.

### Job2034 terminal matrix

Job2034 ended rc1 after all four remaining03/04 cells were attempted. Each
ended with guest console inactive for600s and no final guest export. The
full retained configurations, scripts, serial, host contention samples and
job memory/receipt records are under pg-cohort-2034. Its peak proportional
process-tree memory is2,357,473,280B with aggregate_budget_exceeded=false.
Candidate serial shows trusted loading and inner publication/restoration
lines, but these are not complete outer lifetime/integrity receipts. Missing
scan/TPS/PG integrity/end-state values remain blank in pg-cohort-arms.csv.

All ten original-plan cells have now been attempted once: four runner passes,
one fully exported overlap-rejected candidate and five incomplete guests.
The only complete control/candidate metric pairs are00/01. The original
five-pair keep rule cannot be evaluated from those two pairs; missing
observations are not zero gain or a verifier rejection. The earlier job2014
was a separate retained setup failure repaired before this timed matrix.

The standard script's Redis benchmark is request-count bounded rather than
duration bounded. A fully exported02-r4 Redis client lasted624.36s and
completed0. The five incomplete guests' last records establish console
silence, not whether that specific client was advancing or stalled.
A fresh independent result review is in progress over plan/code/all raw
records to assess interpretation and whether a demonstrated tool defect
exists. No failed timed arm has been repeated at this point.

## Final review of the authorized PostgreSQL cohort

The fresh independent review is recorded in pg-cohort-result-review.md. Run
status is incomplete, hypothesis inconclusive, supporting evidence with a
policy/workload boundary. All ten timed cells have terminal attempts; only
pairs00/01 are complete. The original five-pair keep rule has no result from
this record. No missing measurement is replaced by zero or by a different arm.

Correction for02-r4: pg_amcheck0 and exported pub/rest1/1 do not establish
all integrity. Its before-withdraw and after-withdraw phase integrity are1;
both HTTP probes report Connection refused while Redis retained bytes agree.
The CSV now explicitly separates pg_amcheck_rc from phase_integrity_codes.
The peer server lifecycle gap is demonstrated: this service-data-disk profile
has no hold_services wait, nginx exits after30s wrk, and subsequent phase
probes target its exited listener. This does not establish data corruption.
The five killed guests' internal progress and causes remain unobserved, so
they are not relabelled as a proven common false-timeout defect.

The original cohort record is closed with the failed and partial evidence
intact. There is no positive or negative five-pair performance verdict, no
new image/component build, no changed check or benchmark tuning, and no paper
edit. A separately specified useful continuation would need new evidence or
a demonstrated repair that addresses the missing comparison; the completed
finite reports in the standing VERIFY brief are not repeated.

## Named runner-defect cohort2261: first new pair

2261 is running with the authorized repaired runner and original five-pair protocol. Its first two arms/one pair have runner/measure0: image/r4 TPS263.880210/750.722271,scan2052.695/1883.595ms,all recorded phase integrity/client/worker/pg_amcheck0 and disk unmount0. Same1GiB relation files show extents58→57 and21→19; full per-file table, file growth and host context are preserved in pg-cohort-runnerfix-2261/first-pair.md with both original raw archives. No partial-prefix keep verdict; four pairs remain, reader2262 waits on original job completion. Historical two pairs and every old failure remain unchanged and are not pooled.

Coordinator storage handling (2026-11-28 11:40 note): the ten8GiB images allocate about47GiB against about50GiB free. The coordinator's existing compressor replaces only closed measured unheld images with lossless gzip files; USECASE does not start a second compressor. The posthoc reader continues using extent directories and logs, records raw/gzip paths and storage sizes as observed, and excludes both .ext4 and .ext4.gz from Git archives. COMPRESSED.txt remains metadata. No image is decompressed for reporting and no benchmark behavior changes.

## Completed named-defect rerun2261

2261/2262 completed0: all ten fresh arms and five actual pairs are present. Under the original independent metric rules, scan benefits image-r4=[169.100,-93.107,-2009.690,-3.322,-984.317]ms, median-93.107ms; TPS benefits r4-image=[486.842061,-243.418947,530.616142,-18.032753,-54.196726], median-18.032753TPS. Both WITHDRAW with original functionality/publication outcomes passing. Paired relative medians-4.676934%/-2.391107% are descriptive. No contention-based exclusion or repeat.

The same1GiB relation files16396 and16396.1 have five paired extent reductions[1,2,4,2,0] and[2,-1,2,8,0], medians2 each; this observed layout reduction is separate from application judgment. All10400 per-file records, unequal-size tails/missing index matches,ten-arm service tails and host context,all original checks and old two historical pairs are in pg-cohort-runnerfix-2261/interpretation.md. The old2-pair prefix is never pooled; original failed/incomplete rows stay unchanged.

All ten runner/measure/unmount and original launch/scan/PG/client/worker/40phase-integrity codes0; transactions/request error fields0. Five trusted1/verified0 final receipts publish/restore1/1/errors0, without separately reconstructing nested publications or claiming verification. Full1983 source files in11archives20473102B,resources andcompressed-image storage receipts retained; no image blobs inGit. ParentpeakRSS2403147776/PSS2381125632,8GiBreference notexceeded/live0;reader26562560/19709952,4GiBnotexceeded/live0. No new image/component/kernel compile,gate,tuning or paper edit. This selected case4 item is closed with both scan/TPS benefits withdrawn, not left pending or retried.

## Final version registration and selector clarification

versions.csv now registers the previously missing r4 built by producer1607 and its actual2261 embedded ordinary-load rejection (-13,R12 ptr_inode off=-144),trusted publication and complete scan/TPS withdrawal. This is not a new replay or site review; no standalone r4 site verdict/count is invented. r3 retains its original verifier/site fields and resolves the stale guest-pending decision with the already recorded1600 project-feature mount refusal and later r4 replacement. No original failed experiment row is rewritten.

Source ext4_mb_normalize_request-r4.c lines270-320 uses inherited EXT4_NODUMP_FL for relation class1 and EXT4_UNRM_FL for WAL class2, avoiding quota project IDs on CONFIG_QUOTA=n. Both classes modify the window: relation16MiB rounded to stripe multiple, WAL16MiB segment-boundary rounding; only unmarked files keep the original window. The final/first-pair reports previously described WAL as original and used project labels without clarifying the flags; that prose is corrected to the actual frozen source. All measurements, medians, artifacts and decisions are unchanged, with no implementation change, tuning, compile, check or guest run.
