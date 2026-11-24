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
