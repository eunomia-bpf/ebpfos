# Per-file ext4 block-allocation policy (todo item 23 P1)

Question: can one ext4 mballoc function be replaced by a policy version that
mainline cannot express, so that database relation files and log files in one
scope get their own preallocation windows while every other file and scope
keeps the original allocator? Mainline has only mount options (stripe=,
delalloc) and global sysfs tunables (mb_stream_req, mb_group_prealloc, ...);
no hook selects a window per file or per cgroup.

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
build. site-config.json and site-config-r2.json are the item 19 replay
inputs (original + candidate).

## Producer and item 19

| Step | Job | Result |
|---|---|---|
| Producer r1 | 1536 | returncode 0 in 15 s, one component entry; package raw/mballoc-policy-20261124/package |
| Item 19 replay, original + r1 (native guest, verify-only, 6144 MiB, 4 vCPU) | 1538 | returncode 0 |
| Item 19 site review r1 | 1539 | original rejected, r1 rejected |
| Producer r2 | 1542 | returncode 0, one component entry; package raw/mballoc-policy-r2-20261124/package |
| Item 19 replay, original + r2 | 1544 | see below |

Both the original function and r1 are refused by the normal verifier at
instruction 6 with the same message, `R5 invalid mem access 'ptr_or_null_'`
(load error -13, first_error_class pointer_provenance): `ac->ac_sb` loads as
`ptr_or_null_super_block`, and the original's first statement,
`EXT4_SB(ac->ac_sb)`, dereferences it unchecked. The refusal lies in code
the policy did not touch. It says nothing about the policy, and it means the
original has no normal acceptance to compare against. r1 can therefore load
only in the trusted tier. r2 exists to move past this refusal without
changing the verifier, compiler or image. Evidence: producer-1536/,
site-review-1538/ (review, both verifier logs, replay record, receipts),
producer-1542/.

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
- Tier: r1 loads only as trusted; r2 is verified only if 1544 accepts it.
