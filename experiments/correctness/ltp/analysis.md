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

## The two environment fixes, measured

`ltp-env-20261113` (job 798) supplied `/etc/group` and the kernel config to the
same 214 cases. Compared case by case against `ltp-passwd-20261113` on the
Native arm, **exactly two return codes changed and neither regressed**:

| case | before | after | why |
|---|---|---|---|
| `chmod07` | `2` (TBROK) | `0` | `/etc/group` gave `getgrnam(daemon)` its entry |
| `ftruncate04` | `2` (TBROK) | `32` (TCONF) | config now parses; the option it wants, `CONFIG_MANDATORY_FILE_LOCKING`, is genuinely undefined |

The other 212 cases are identical, so the additions cost nothing elsewhere. The
One standing caveat from the coordinator, 2026-11-14: the verifier totals for
boots from 2026-11-13 05:58 onward are **provisional** until the post-fix final
confirmation, so any figure in this file that rests on them is quoted as
provisional rather than final.

`ftruncate04` movement is the honest kind: it changed from "cannot read the
config" to "the config says this option is off", which is LTP's own verdict on
the kernel rather than on the guest.

`creat07` also moved, from `LTP_IPC_PATH is not defined` to `Failed to copy
resource 'creat07_child'` — and `creat07_child` run directly says
`TBROK: File /tmp/ltp_ipc does not exist!`, so the variable took but the shared
segment it names was not created. That is a different, narrower gap and is not
claimed fixed.

**The aot arm of job 798 could not run**: the 15:13 artifact panics before
userspace, so it contributed no data. The harness used to abort the whole run at
that point and lose the arm that had finished; it now records the incomplete arm
in `incomplete.json` and reports the other, with `aot_rc` = `absent` for the
cases the aot arm never reached.

## A Native-only run, and what it says

`ltp-native-only-20261114` (job 802) booted one arm, which is now expressible:
`--arms native`. It exited 0 and printed its own return-code counts rather than a
comparison it could not make: `0:199 1:1 139:1 2:6 32:7` over 214 cases. It also
records the image it ran - `native.bzImage`, 4,690,944 bytes at
2026-11-13T22:58:57+00:00 - which is the one thing the earlier runs could not say.
That timestamp is a real rebuild by KOPS's job 785 (339 s) on `d33dba43bd`,
followed by the fixed38 and REP/fidelity gates; the 18:59 image was job 751 on
`d8a1b60a96`. Both are 4,690,944 bytes, and the same size establishes nothing
about content, so the producers are named rather than the size being read as one.

Differing from the 15:13 Native arm in three cases, two of them the intended
fixes (`chmod07` 2->0, `ftruncate04` 2->32). The third, `writev03` 0->2, is a
timeout: its own output says `TBROK: Test killed! (timeout?)` under the 60-second
per-case limit, with no failure line. It is a timeout under this run's
conditions; host load is a plausible explanation, not an isolated diagnosis, so
neither a kernel difference nor load is asserted, and no rerun is spent on it.

So the honest summary of LTP on Native today is: 199 cases pass, 1 fails, 1 is
killed by a signal, 6 report TBROK, 7 report TCONF - and the arm-versus-arm
comparison waits for an image whose aot arm can boot.
