# Per-syscall cost: Native against the compiled image

Seven syscall loops in one static binary (`syscall-bench.c`), one boot per
image, both processes pinned to CPUs 0–3, the same iteration counts and the
same input file in both. One number per mode: nanoseconds for the whole loop
divided by its iterations. Raw: `TREE/raw/attribution/syscalls-20261112d/`.

| mode | what one iteration does | Native | compiled | ratio |
|---|---|---:|---:|---:|
| `getpid` | one `getpid` (floor) | 78.5 ns | 82.3 ns | **1.048x** |
| `write` | 64 KiB to `/dev/null` | 101.6 ns | 107.9 ns | 1.062x |
| `pipe` | write+read 4 KiB on one pipe | 347.4 ns | 371.4 ns | 1.069x |
| `socket` | 1 KiB round trip, UNIX socketpair | 534.6 ns | 572.6 ns | 1.071x |
| `read` | `pread` 64 KiB from tmpfs | 2.55 µs | 2.67 µs | 1.049x |
| `mmap` | map 1 MiB, touch 256 pages, unmap | 172.3 µs | 198.9 µs | **1.154x** |
| `exec` | `fork` + `execve` + `waitpid` | 144.6 µs | 167.2 µs | **1.156x** |

## What the shape says

The cost is not spread evenly: **the two syscalls that touch many replaced
definitions pay 15 %, and every cheap one pays 5–7 %.** A `getpid` reaches a
handful of compiled functions and costs 3.8 ns more; an `mmap` of 256 pages
reaches the fault, the VMA and the page-cache paths, and costs 26.6 µs more.

This is the same figure as fork (median 1.159x over ten alternating pairs,
`fork-pairs-20261112.md`) and it locates it: the overhead is proportional to
how many compiled definitions a path crosses, not a fixed cost per syscall.
Between a floor of 1.048x and the heavy paths at 1.156x, the gap on a real
workload is set by which paths it uses.

## Limits

One boot per image, one run per mode, so each cell is a single observation;
the modes are microsecond-to-millisecond loops so their internal variance is
small, but the two boots differ in host state and that is unmeasured here.
`mmap` includes 256 page faults per iteration, so the ratio covers the fault
path plus the map/unmap syscalls, not the syscall alone. `exec` reuses a
fork+exec+wait loop, so it carries the fork cost measured separately. The
`read` mode reads tmpfs, not the disk image.