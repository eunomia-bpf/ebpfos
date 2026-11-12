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

The comparison table is written when the run completes (`results.csv`,
`differences.csv`); this file records the setup and the reading rule, and the
numbers below are filled from that run only.
