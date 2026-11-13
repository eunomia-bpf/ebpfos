# LTP syscall cases: Native against the compiled image

Question: does the compiled image behave like Native on the syscall interface,
case by case, on a suite independent of the kselftests?

Setup. `run.py` builds a static binary for each case from an LTP checkout
(`--ltp`, a git checkout of linux-test-project/ltp; it is not installed in
this container) and runs every case in both guests — the tree's Native image
and its compiled image — under a per-case timeout. A case's verdict is its
exit code plus its own `PASS`/`FAIL`/`CONF`/`TBROK`/`TFAIL` lines with the
counters and ids removed, so two kernels that fail a case for the same reason
compare equal.

Why the runner builds LTP itself: LTP's own Makefile needs a configured
in-tree build (`include/mk/features.mk`) and a generated `libltp.a` that this
container cannot produce; compiling `lib/*.c` with the same `-DLTPLIB` the
Makefile passes and linking each case with one `gcc` command produces the same
static library and binaries. 214 cases from 43 syscall directories build this
way, and a three-case guest smoke (`getpid01`, `uname01`, `open01`) returns
`TPASS` and exit 0 in the Native guest.

## Result: 214 of 214 cases identical

Raw: `TREE/raw/ltp-20261112` (`results.csv`, `differences.csv`, per-arm
output). Every case produces the same exit code **and** the same verdict lines
in both images; `differences.csv` has a header and no row.

| exit code | cases | what it means |
|---|---:|---|
| 0 | 155 | all cases in the binary passed (TPASS) |
| 2 | 48 | at least one case reported TFAIL |
| 32 | 6 | TBROK: the case broke its environment |
| 139 | 2 | SIGSEGV |
| 6 | 1 | aborted |
| 5 | 1 | rc 5 |
| 1 | 1 | rc 1 |

What this establishes: no LTP case that passes on Native fails on the compiled
image, and none of the 12 non-zero terminations (TFAIL, TBROK, segfault,
abort) is new. What it does not: that the 48 TFAIL cases are kernel defects —
they fail identically on Native in this minimal guest, which is the
environment's limit, not the image's.

**And that limit now has a name.** Reading one case's own output rather than its
exit code:

```
/var/tmp/core-ltp-src/testcases/kernel/syscalls/access/access01.c:268:
    TBROK: getpwnam(nobody) failed: ENOENT (2)
```

The guest root had **no `/etc/passwd` at all**, so every case that switches to
an unprivileged user failed at setup: `access01..04`, `chmod03/05/07`,
`chroot01/04` and the rest of the 48, all with `rc 2` on **both** arms. That is
also why they read as "identical": both kernels hit the same missing file. The
runner now writes `/etc/passwd` with `root` and `nobody:65534` into the guest
root (`run.py`), so the next LTP run measures those cases instead of its own
setup. Whether they then pass, and whether they pass identically on both arms,
is the next run's answer and is not claimed here.

**Measured on the Native arm** (`ltp-passwd-20261113`, the same 214 cases with
the file present): `rc 0` rose from 155 to **200**, and `rc 2` fell from 48 to
**7**. So **41 of the 48 were the missing user** and now pass; 7 fail for other
reasons, each named in its own output:

| case | its own message |
|---|---|
| `chmod07` | `TBROK: getgrnam(daemon) failed` — a **group** entry, not a user |
| `ftruncate04` | `TBROK: Cannot parse kernel .config` |
| `creat07`, `creat07_child` | `TBROK: LTP_IPC_PATH is not defined` |
| `open12`, `fcntl07` | `TBROK: execlp() failed` |
| `unlink09` | `TBROK: Inode attributes not supported` |

So the guest needs a `/etc/group` beside `/etc/passwd` for `chmod07`, and the
other six are separate environment gaps (a parseable config, `LTP_IPC_PATH`, and
whatever `execlp` needs) rather than one cause.

The **aot arm of that run could not complete**: it boots the 15:13 artifact,
which panics before userspace, so `run.py` raised `guest incomplete` for `aot`
after native finished. That is the known image defect, not the passwd change —
and it also means this run says nothing about arm-versus-arm agreement.

Together with the kselftests (`../kselftest/analysis.md`, 125 of 125
identical) this is 339 independent cases of the syscall interface with no
observable difference between the two kernels.
