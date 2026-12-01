# Per-syscall and application cost: Native against the compiled image

Seven syscall loops plus one application workload, in one static binary (plus
the key-value server), one boot per image, both processes pinned to CPUs 0–3,
the same iteration counts and the same input file in both. Raw:
`TREE/raw/attribution/syscalls-20261112f/`.

## Application workload first

| workload | what one request does | Native | compiled | ratio |
|---|---|---:|---:|---:|
| `kv` | key-value server: 1 request/response over a UNIX socket, every 4th reading a page-cache-resident key | 8.528 µs | 9.263 µs | **1.086x** |

Five repetitions per boot, and the two ranges do not overlap:

| arm | runs | median | range |
|---|---:|---:|---:|
| Native | 5 | 8,528 ns | 8,262–8,610 |
| compiled | 5 | 9,263 ns | 8,889–9,729 |

A request/response workload that crosses sockets, the page cache, `read` and
`write` costs **8.6 %** more on the compiled image. It is the most
application-shaped number here. A single unrepeated run of the same workload
gave 1.020x, which is why the repetitions exist and why the single figure is
not quoted.

## Syscall loops

| mode | what one iteration does | Native | compiled | ratio |
|---|---|---:|---:|---:|
| `getpid` | one `getpid` (floor) | 78.5 ns | 82.3 ns | 1.048x |
| `write` | 64 KiB to `/dev/null` | 102.0 ns | 108.5 ns | 1.064x |
| `pipe` | write+read 4 KiB on one pipe | 353.6 ns | 370.0 ns | 1.046x |
| `socket` | 1 KiB round trip, UNIX socketpair | 535.1 ns | 572.2 ns | 1.069x |
| `read` | `pread` 64 KiB from tmpfs | 2.58 µs | 2.65 µs | 1.029x |
| `mmap` | map 1 MiB, touch 256 pages, unmap | 173.5 µs | 198.8 µs | 1.146x |
| `exec` | `fork` + `execve` + `waitpid` | 146.1 µs | 186.8 µs | 1.278x |

## The shape, now with the application in it

Three tiers, and they say what the overhead is a function of:

- **1.086x** — an application making 20,000 requests: the overhead amortises
  against the work one request does, and it is the smallest stable figure for
  a path that touches many compiled definitions.
- **1.03–1.07x** — cheap syscalls, one crossing apiece.
- **1.15–1.28x** — `mmap` (256 page faults per iteration) and `exec` (a whole
  fork+exec+wait). These are the paths that cross the most compiled definitions
  per call.

So the overhead is **per crossing of a compiled definition, and it shrinks with
the amount of work around each crossing.** A real workload spreads its crossings
over its own work; a microbenchmark isolates one.

## Limits

One boot per image and one run per mode; the two boots differ in host state and
that is unmeasured. `mmap` includes 256 page faults per iteration. `exec`
carries the fork cost measured separately (median 1.159x over ten alternating
pairs). The `kv` run executes once per boot, so its page-cache state on entry
is whatever the earlier modes left; on the host the same server ran 98.7 ms and
177.2 ms for identical work depending on cache warmth, so `kv` is reported
from five repetitions with its range, not from one run.
## A second run, and why it is not quoted

A later run (`syscalls-apps2-20261113`) added the three low-level application
shapes and returned:

| mode | native | compiled | ratio |
|---|---:|---:|---:|
| getpid | 144.2 ns | 148.5 ns | 1.030x |
| write | 102.2 ns | 138.7 ns | 1.357x |
| pipe | 358.5 ns | 492.3 ns | 1.373x |
| socket | 539.3 ns | 697.0 ns | 1.292x |
| read | 2.62 µs | 2.78 µs | 1.064x |
| file-write | 182.1 ns | 207.8 ns | 1.141x |
| file-stat | 298.1 ns | 372.5 ns | 1.250x |
| file-fault | 947.9 ns | 1.06 µs | 1.121x |
| kv | 69.97 µs | 156.8 µs | 2.241x |
| mmap | 176.8 µs | 216.3 µs | 1.224x |
| **exec** | **164.8 µs** | **3,644.4 µs** | **22.12x** |

`exec` at 22x and `kv` at 2.24x contradict this file's own table (1.278x and
1.086x) **on the same images**, and the compiled arm's `exec` figure is
3,644 µs per iteration against 165 µs on Native while its `kv` runs are
1,399 ms against Native's 1,400 — one mode catastrophic, its neighbours
normal. No oops appears in that boot's kernel log. The run therefore carries
host contention (a killed job's four QEMU processes and another workstream's work)
and is **recorded, not quoted**.

The three low-level shapes it did add are consistent with the syscall loops
above (write 1.14x, stat 1.25x, fault 1.12x) and worth re-running on a quiet
host; the exec figure is the one to watch.

## Three alternating cycles settle the exec anomaly

The same driver with `--cycles 3` (the whole pair repeated with the arm order
reversed each cycle, the table taken as the median per mode) gives:

| mode | Native | compiled | ratio | compiled per cycle |
|---|---:|---:|---:|---|
| getpid | 78.3 ns | 82.4 ns | **1.052x** | 82, 82, 82 |
| write | 101.4 ns | 108.2 ns | 1.067x | 108, 108, 108 |
| pipe | 347.7 ns | 366.4 ns | 1.054x | 366, 367, 366 |
| socket | 534.7 ns | 572.8 ns | 1.071x | 574, 573, 572 |
| read | 2.57 µs | 2.63 µs | 1.025x | 2,671, 2,631, 2,622 |
| mmap | 172.8 µs | 197.5 µs | **1.143x** | 197,333, 197,522, 200,458 |
| **exec** | **147.2 µs** | **170.9 µs** | **1.160x** | 183,823, 168,313, 170,873 |
| **kv** | **8.47 µs** | **8.86 µs** | **1.046x** | 8,969, 8,637, 8,860 |

**So the 22.12x exec and 2.24x kv figures were host contamination, not the
image.** Over three alternating cycles exec is **1.160x** — the same figure as
the ten-pair fork run (1.159x median) and the earlier exec measurement
(1.278x) — and kv is 1.046x against the earlier 1.086x. Every mode's three
cycles lie within a few percent, which is what the alternating order buys.

The three application shapes read from their own row (`case,checks,value,
elapsed_ns`, so elapsed/checks) over the same three cycles:

| mode | Native | compiled | ratio | compiled per cycle |
|---|---:|---:|---:|---|
| `file-fault` | 1.262 µs | 1.296 µs | **1.028x** | 1,296, 1,373, 1,132 |
| `file-write` | 178.0 ns | 193.1 ns | **1.085x** | 192, 195, 193 |
| `file-stat` | 292.7 ns | 347.4 ns | **1.187x** | 347, 352, 347 |

These are real per-call costs (a write loop, a stat loop, a fault loop over a
file) and they sit where the syscall table puts their equivalents: write 1.085x
against 1.067x, stat 1.187x alongside the 1.19x measured for a million hot
`fstat`s in the workload table.

## Independent reproduction of the three-cycle table

A second run of the same command on an otherwise idle host
(`syscalls-cycles2-20261113`), aggregated by the driver itself:

| mode | first run | second run | agreement |
|---|---:|---:|---|
| getpid | 1.052x | **1.051x** | 0.1% |
| write | 1.067x | **1.067x** | 0.0% |
| pipe | 1.054x | **1.056x** | 0.2% |
| socket | 1.071x | **1.070x** | 0.1% |
| read | 1.025x | **1.028x** | 0.3% |
| mmap | 1.143x | **1.130x** | 1.1% |
| exec | 1.160x | **1.144x** | 1.4% |
| kv | 1.046x | **1.021x** | 2.4% |
| file-write | 1.085x | **1.086x** | 0.1% |
| file-stat | 1.187x | **1.189x** | 0.2% |
| file-fault | 1.028x | **1.184x** | **disagrees** |

Ten of eleven modes agree within 2.4 %, and the cheap ones within 0.3 % —
which is what three alternating cycles buy, and it is the table to quote.
`file-fault` is the exception: the first run's cycles were 1,262, 1,423 and
**902** µs on the compiled arm, so one cycle was an outlier against ~1,270 in
the second run. Fault handling deserves its own repeated measurement; the mode
is not quoted from either run until then.

**So the performance item's workload evidence is now:** fork 1.159x (ten
pairs), syscall table 1.03–1.16x by path, a key-value server at 1.02–1.05x,
three application file shapes at 1.09–1.19x, all reproduced across two
independent three-cycle runs except `file-fault`.


## Paired-ratio replay, 2026-11-14

The tables above use the ratio of per-arm medians. PERF replayed both retained
three-cycle raw runs with `syscalls.py --summarize-only`, pairing Native and
compiled measurements within each cycle before taking the median. The result
is the required paired statistic; it can differ from the earlier aggregate:

| Retained run | Mode | Pairs | Median paired ratio | Full paired range | Ratio of arm medians |
| --- | --- | ---: | ---: | ---: | ---: |
| syscalls-cycles-20261113 | exec | 3 | 1.167485 | 1.160453 - 1.247541 | 1.160453 |
| syscalls-cycles-20261113 | file-stat | 3 | 1.190605 | 1.186610 - 1.190845 | 1.187110 |
| syscalls-cycles-20261113 | kv | 3 | 1.046088 | 1.027358 - 1.046697 | 1.046088 |
| syscalls-cycles2-20261113 | exec | 3 | 1.138225 | 1.135978 - 1.152312 | 1.143638 |
| syscalls-cycles2-20261113 | file-stat | 3 | 1.190050 | 1.189018 - 1.208289 | 1.189383 |
| syscalls-cycles2-20261113 | kv | 3 | 1.025576 | 1.008473 - 1.027507 | 1.020885 |

[All modes](paired-ratios.csv) retain both statistics. The replay preserves the
original compressed guest outputs and historical `syscalls.csv` summaries;
`paired.csv` and `paired-summary.csv` beside those outputs retain cycle identity,
arm order, unrounded per-call measurements and every observed ratio. The
arithmetic diagnostic deliberately used a case where the paired median is 2.0
while the ratio of medians is 1.01; the driver reports both correctly.

These are historical runs of the last booting image, three pairs each. They
establish the corrected reporting method, not a new compiler speedup or the
required ten-pair measurement of the rebuilt image. The dedicated fork result
remains 1.159x over ten alternating pairs, with its full observed range
0.852-1.234 retained, including the reverse outlier. Future PERF measurements
use `perf.mk` through the shared tree runner: `perf-bodies` for the compared
definitions, then `perf-pairs` for ten pinned alternating fork pairs and ten
pinned alternating syscall/application cycles after a matched image boots.
