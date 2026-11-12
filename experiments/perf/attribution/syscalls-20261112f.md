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