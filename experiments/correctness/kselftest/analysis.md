# System-call selftests: Native against the compiled image

Raw: `TREE/raw/kselftest-20261111b` (`results.csv`, per-test `native/` and
`aot/` output). 125 static syscall selftests, built once and run in two
guests: the Native image and the compiled image.

A selftest's exit code is not a verdict on the kernel by itself — several of
these tests fail or time out on stock Linux in a minimal guest. What the pair
shows is whether the compiled kernel behaves the same, so each test is compared
with itself:

| exit code | meaning here | tests |
|---|---|---:|
| 0 | passed | 70 |
| 1 | TAP `not ok` or a failing assertion | 36 |
| 4 | skipped (missing prerequisite) | 6 |
| 134 | SIGABRT | 1 |
| 139 | SIGSEGV | 3 |
| 143 | SIGTERM, i.e. the 10 s timeout | 9 |

**Every one of the 125 tests produces the same exit code and the same output
lines in both images: 125 of 125 identical.** `differences.csv` has a header
and no row.

What this establishes: no test that passes on Native fails on the compiled
image, and none of the 13 non-zero terminations (abort, segfault, timeout) is
new. What it does not establish: that the 36 `rc=1` tests are kernel defects or
not, because the same 36 fail on Native; and nothing about a path no test
exercises. Reading them needs the same comparison, which is what the LTP run
extends.

An earlier run of this pair (`raw/kselftest-20261111`) reported 0 differences
over the same 125 tests; this one is the retained raw the numbers come from.
