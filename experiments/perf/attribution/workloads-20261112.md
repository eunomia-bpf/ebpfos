# Workload cost on the isolation image: five alternating cycles

Four of the project's unchanged `low-level` workloads, each a million calls of
one thing, on the compiled image against its own Native base. Five cycles,
the arm alternated every cycle (`measure4.py --run imagecost-20261112`), so
each case has five paired observations. Raw:
`TREE/raw/specialization/imagecost/imagecost-20261112/imagecost.csv`.

| case | what one call does | Native median | compiled median | ratio of medians | median paired ratio | paired range |
|---|---|---:|---:|---:|---:|---:|
| `syscall-cost` | one `getpid`, entry only | 72.9 ms | 77.3 ms | 1.061x | **1.058x** | 0.823–1.342 |
| `file-read` | 1 M × 64 B hot pread, tmpfs | 165.1 ms | 184.3 ms | 1.116x | **1.116x** | 0.983–1.248 |
| `file-stat` | 1 M hot `fstat` | 305.1 ms | 364.3 ms | 1.194x | **1.193x** | 1.099–1.195 |
| `fork-syscall-cost` | 1,000 fork → first `getpid` | 28.3 ms | 38.0 ms | 1.345x | **1.343x** | 0.818–1.945 |

## Reading it

- **Entry only costs 5.8 %** (`syscall-cost`). An independent harness measured
  the same thing at 1.048x (`syscalls-20261112d.md`, `getpid` loop): two
  methods, two boots, the same answer. The replaced syscall entry itself is
  cheap.
- **A body path costs 12 %** (`file-read`), and **a metadata path 19 %**
  (`file-stat`). More compiled definitions crossed, more cost.
- **Fork costs 34 %** in this harness, against **1.159x median over ten pairs**
  in the dedicated fork run. The difference is the workload: this case measures
  fork → first `getpid` in one process with 3,000 iterations, the pairs run
  300,000 forks of a subshell. Both are reported; neither is discarded.
- `file-stat` has the **tightest spread** (1.099–1.195 over five cycles) and is
  the most reliable single number here.
- `fork-syscall-cost` has the widest (0.818–1.945), which is why the dedicated
  ten-pair run exists.

## Limit

Five cycles per case, small iterations, shared host. The paired median is the
figure to use; the ratio of medians is shown for completeness and agrees with
it in three of four cases. Retired instructions (a host-side counter over the
QEMU tree) are in the CSV and are not used here, because they include the
emulator's own work.

## What the brief's application workloads still need

A key-value server, an sqlite run and an in-kernel compile are not among these
four: each needs a workload binary in the guest and a request pattern. They
remain to be built; what is measured here is the syscall-and-body shape those
workloads are made of.