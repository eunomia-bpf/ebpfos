# Which buffer owns the ext4 superblock during a mount?

A failed second read left the old address in `s_es` after the mount
dropped its first buffer reference. On successful reads the same address
reappeared with a different buffer. A non-null address alone cannot
establish that the mount still holds a reference covering a read.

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

The additional archive
`results/verified-scopes/72b47a89ea-ext4-reload-574c81e469d6/raw.tar.gz`
contains the two later boots. Extract it outside the checkout and run
`bash DIR/replay.sh DIR` from the repository root with `DIR` replaced by
the extraction path. It uses the saved checker for 5844 and the current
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
