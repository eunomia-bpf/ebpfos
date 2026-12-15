# Which buffer owns the ext4 superblock during a mount?

On the tested 4 KiB filesystem, the address in `s_es` survived a buffer
replacement in all 12 observed reloads. The mount dropped its reference to
the first buffer before reading the second. Equal addresses alone cannot
establish that the old reference still covers a read.

## What ran

Two independent boots used the same x86-64 image from kernel revision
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
The runner checks the instruction layout and compares the guest kernel
notes, including the build ID, with the checked executable before enabling
probes. It checks the size and modification time of the snapshot backing
file. The component manifest must match [config.json](config.json).

The private archive
`results/verified-scopes/4156275e10-ext4-mount-574c81e469d6/raw.tar.gz`
contains both runs. Extract it outside the checkout and pass its two
directories to `check.py 5827=first 5829=second` to reproduce
[results.csv](results.csv). Keep the traces private because they contain
guest addresses.

Earlier jobs 5782 and 5784 ran the same three phases at `f5ac8e8ad8`,
before the kernel notes and program ID checks existed. Their archive
`results/verified-scopes/f5ac8e8ad8-ext4-mount-574c81e469d6/raw.tar.gz`
holds them under `fifth` and `final`. Replayed with `check.py` from
`18a075e78b`, each recorded the same rows: 2 reloads, 2 with the same
address and a new buffer, and 2 hits per phase, native before and after,
verified while active.

These observations cover two mount failures and a successful unmount.
They do not establish a bound on every filesystem's private object,
cover a failed second read, or establish full-path verification.
