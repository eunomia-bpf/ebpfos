# Which buffer owns the ext4 superblock during a mount?

A failed second read left the old address in `s_es` after the mount
dropped its first buffer reference. On successful reads the same address
reappeared with a different buffer. A non-null address alone cannot
establish that the mount still holds a reference covering a read.

## Where does the mount read the descriptor size?

Jobs 6102 and 6104 measured three inlined comparisons in
`ext4_group_desc_init`. The initial attempt (6100) failed its hit
check because six standalone descriptor readers had no hits. Both
subsequent boots kept these six sites as negative controls. The
snapshot has 1,048,576 blocks in groups of 32,768 and 64-byte
descriptors. Each of the two attempts reaching group initialization
per phase must visit all three comparisons in order for every group.

| Observation per boot | Before | Active | After rollback |
| --- | ---: | ---: | ---: |
| Allocations returned and matched to attachment | 4 | 4 | 4 |
| Inlined comparisons for block bitmap, inode bitmap and inode table combined | 192 | 192 | 192 |
| Standalone descriptor reader hits | 0 | 0 | 0 |

Each allocation requested 2,240 bytes. The argument at each size
comparison matched both the returned address and the current parent
field. The reads occurred after buffer installation and before the
journal option check in the same mount task. Neither early failure
reached these comparisons. Only the journal option reader was
published under `safe`. The descriptor comparisons ran in native
code. This measurement supplies no read permission and does not
establish the lifetime of an arbitrary object at a separate entry.

Replay the two boots with `check.py 6102=guest2 6104=guest3` using
the extracted directories from
`results/verified-scopes/edfe355100-mount-bounds/raw.tar.gz`.
The archive also retains the initial failure. The second boot used
the disk geometry check at `edfe355100`. Both recordings passed
the stricter replay, including the per-task order and counts.
Each phase rejected 40 earlier pointer changes and 20 additional
changes to allocation and descriptor records.

## Which object reaches the reader?

The source passes a superblock to `ext4_has_journal_option`. On the
x86-64 image at `2c8f409ec852`, the caller loads `s_fs_info` into the
first argument register. The reader starts with a load at offset 120
from that private object. We sampled the register on the read-only
`noload` path before the call, leaving the call site free for redirection.

Jobs 6064 and 6065 at `c90d653777` matched the argument to both the
parent field and the object installed by that mount. Each boot ran
four mounts before publication, while active and after rollback.

| Job | Reader arguments matched | Failed mounts cleared before release | Unmounts cleared before release | Phases reusing the parent address across the two calls |
| --- | ---: | ---: | ---: | ---: |
| 6064 | 6/6 | 9/9 | 3/3 | 3/3 |
| 6065 | 6/6 | 9/9 | 3/3 | 0/3 |

In all three cases of parent address reuse the private object address
changed. Grouping observations by parent address alone would join two
different mounts. The checker follows each attempt from installation
to the release argument, including failure before the reader runs.
At each release site the parent field was zero and the argument matched
the original private object. The probes never read through a released
pointer. These observations cannot establish the extent of an arbitrary
private allocation or a lifetime guarantee for concurrent readers.

Each active phase recorded two verified hits and zero native hits.
The native body ran twice in each surrounding phase. The caller stayed
native throughout.

## Failed second read

Jobs 5844 (`fdb6f7144b`) and 5847 (`72b47a89ea`) added a fourth mount
in each phase. In the guest, a read-only loop device exposed just the
first 2 KiB of the snapshot. The 1 KiB read at offset 1024 succeeded.
The next 4 KiB block could not fit. In all six short-device attempts the
reader returned `ERR_PTR(-ENOMEM)`, the mount returned `-ENOMEM` and the
option check was never reached. The probe recorded the value of `s_es`
without reading through it.

Job 5847 also tracked `s_sbh`, the field that holds the backing buffer.
Each row below combines the three phases of this boot.

| Second read | Attempts | Old address still in `s_es` at return | `s_sbh` empty at return | Second buffer installed |
| --- | ---: | ---: | ---: | ---: |
| Failed | 3 | 3 | 3 | 0 |
| Succeeded | 6 | 6 | 6 | 6 |

On each successful read, `s_sbh` was still empty immediately after the
new `s_es` store. The next probe observed the returned buffer in `s_sbh`
and the new data address plus 1024 in `s_es`. Both boots recorded two
native hits before publication, two verified hits and zero native hits
while active, and two native hits after rollback.

## Original three mounts

Jobs 5827 and 5829 used the same x86-64 image from kernel revision
`574c81e469d6` and a disposable snapshot of the compilation disk. Each boot
ran three read-only mounts before, during and after global publication of
`ext4_has_journal_option` under `safe`. The verified body has 23 instruction
slots, no calls and no native payload. The caller remained native.

| Mount options | Observed result in each phase | Reference dropped at |
| --- | --- | --- |
| `sb=2` | Invalid superblock, no option check, EINVAL | Initial read failure path |
| `noload,commit=10` | Non-null option, diagnostic naming commit, EINVAL | Replacement and failed mount cleanup |
| `noload` | Null option, success, then unmount | Replacement and teardown before clearing private state |

The first read used a 1 KiB block with offset zero. Both later paths
dropped that buffer, switched to 4 KiB and stored the new data address
plus 1024 bytes into the same private object. Cleanup passed the second
buffer to the release function. A release call establishes a reference
drop, not when the allocator can reuse storage.

| Phase across two boots | Native body hits | Verified body hits |
| --- | ---: | ---: |
| Before | 4 | Unpublished |
| Active | 0 | 4 |
| After rollback | 4 | Unpublished |

Each sample matched the mount task, instruction pointer, top frame and
mount stack. The active breakpoint came from the JIT entry of the sole
program ID in the published kernel membership. The native breakpoint
stayed at the same instruction across all three phases. Both rollbacks matched their publication identifiers and left
empty lists. Normal journal loading skipped this callback. A separate
trial probing the call instruction itself observed native execution
despite publication. The measured runs observe the return site and use
hardware execution samples to distinguish the bodies.

## Reproduction

Run `run.py TREE COMPONENT RECORDER TERMINAL_LIBRARY OUT` from the
repository environment with its root on the module path. Supply the
matching native image tree, the prepared single-entry component directory
(unit `0_26224` on this image), the guest recording executable and its
terminal library, and a fresh output path. Keep assertions enabled.
Supply the terminal library from the same guest distribution as the
recorder. The runner searches its directory for additional shared
libraries and stages them under the guest library directory. Libraries
already staged for the publication command keep their original paths.
The runner checks the instruction layout and compares the guest kernel
notes, including the build ID, with the checked executable before enabling
probes. It checks the size and modification time of the snapshot backing
file. The component manifest must match [config.json](config.json).

Replay requires the retained `guest/active.data.gz` recording. The checker
reads the BPF symbol registration at the published JIT entry and compares
the complete symbol, including its tag, with each active frame and its
origin. Missing or ambiguous registrations fail the check. This checks
agreement with the recording and does not authenticate the recording.
Run `test_replay.py` for the host checks with synthetic records.

The original private archive
`results/verified-scopes/4156275e10-ext4-mount-574c81e469d6/raw.tar.gz`
contains both runs. Use `check.py` from `792da55d22` with
`5827=first 5829=second` for the first six rows of [results.csv](results.csv).

For jobs 6064 and 6065 use revision `d4562df66e` and extract
`results/verified-scopes/c90d653777-mount-private/raw.tar.gz` outside
the checkout. Run `bash DIR/replay.sh DIR` from the repository root,
substituting the extraction path for `DIR`. It checks the final six
rows and rejects 40 individual pointer changes per phase, 240 in all.
Run `python3 DIR/ids.py DIR/second DIR/repeat` to compare address reuse.
The same archive includes job 6061 with the earlier release checks alone.

The additional archive
`results/verified-scopes/72b47a89ea-ext4-reload-574c81e469d6/raw.tar.gz`
contains jobs 5844 and 5847. At revision `0d70d2d13b`, extract it
outside the checkout and run
`bash DIR/replay.sh DIR` from the repository root with `DIR` replaced by
the extraction path. It uses the saved checker for 5844 and that revision's
checker for 5847. It compares the combined rows with the table and checks
20 and 24 altered records respectively. The reload count includes only
successful second reads. Keep raw traces private because they contain
guest addresses.

Earlier jobs 5782 and 5784 ran the same three phases at `f5ac8e8ad8`,
before the kernel notes and program ID checks existed. Their archive
`results/verified-scopes/f5ac8e8ad8-ext4-mount-574c81e469d6/raw.tar.gz`
holds them under `fifth` and `final`. Replayed with `check.py` from
`18a075e78b`, each recorded the same rows: 2 reloads, 2 with the same
address and a new buffer, and 2 hits per phase, native before and after,
verified while active.

These observations cover three failure paths and a successful unmount
on one image. They establish neither a general lifetime bound for private
objects nor verification of the entire mount path.
