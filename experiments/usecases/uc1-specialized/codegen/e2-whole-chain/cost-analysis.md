# Where the image's cost actually sits: entry, bodies, addresses

## Question

This historical cohort measured the compiled image at 1.12 times Native for
a hot read, 1.18 for a hot stat and 1.83 for fork. Its emitted code contains
four stock-JIT probe-load range tests at the `pt_regs` loads and additional
address formation. Those tests are not replacement requirements, and AOT ELF
relocations can preserve RIP-relative operands. This comparison describes
the emitted cohort; it does not isolate each cost experimentally.

## The entry's share is small

`syscall-cost` is one million `getpid` calls and nothing else: no file, no
allocation, no body worth naming.

| Case | Native | Compiled | Ratio | Per operation |
|---|---:|---:|---:|---:|
| `syscall-cost` (entry only) | 73.76 ms | 76.55 ms | **1.0378** | +2.7 ns |
| Hot pread | 163.87 ms | 183.58 ms | 1.1211 | +18.8 ns |
| Hot stat | 329.48 ms | 380.59 ms | 1.1752 | +48.7 ns |
| Raw fork | 28.82 ms | 56.69 ms | 1.8285 | +27.2 µs |

The entry overhead is 2.7 ns per call and its range is the tightest of the
four: [1.0366, 1.0448], all five pairs above 1.03. It includes the four visible
probe-load range tests and other entry emission; their individual share was
not isolated. It is 3.8% of a `getpid`. The measured read gap is 18.8 ns per
operation, seven times the entry figure; the stat gap is 48.7 ns, eighteen
times. Recorded body growth (`vfs_read` from 116 to 181 instructions and
`shmem_file_read_iter` from 147 to 191) identifies compiler costs to investigate,
without assigning the entire remaining elapsed difference to those bodies.

## Fork is the exception, and it is two effects

Fork's 27.2 µs per call cannot come from the entry (2.7 ns) or from the chain's
instruction growth (1.31). The chain's page span barely moves, eight to nine
4 KiB pages, so it is not a footprint effect either. What is left is what the
copies do differently once inside:

| Fork-chain property | Native | Compiled |
|---|---:|---:|
| Instructions | 2,183 | 2,854 (1.31) |
| `movabs` (absolute addresses) | 8 | 91 |
| RIP-relative operands | 53 | **0** |
| Image `.text` bytes | 7,517,568 | 15,724,576 (2.09) |
| Pages this workload's chain spans | 4 | 6 |

The second row is why the first does not matter here: of the 2,004 extra
pages the image adds, this chain can address at most two. See
[footprint.md](footprint.md).

Every one of the 53 relative operands became an absolute address in a register
first, plus 38 more sites that were not relative in Native, for 83 extra
`movabs`. A `movabs` is a ten-byte instruction feeding a load or a call, so
each such site costs an extra instruction and an extra dependency in the
address chain, and the sites sit inside `copy_thread` (+67 loads),
`copy_signal` (+58) and `cgroup_can_fork` (+52) - the three functions that
walk per-task state most.

Measured fork is 1.83 while its bodies grow 1.31. The remainder is consistent
with those address chains and with the wider callee set a fork reaches, but
this report does not prove the split: proving it would need a build with the
absolute-address sites removed, which is an emission change.

## What this means for the target number

The private pread chain measured 1.0512 against matched stock. Its own read
path costs 18.8 ns per operation more than Native in the whole-image
comparison, while the separate `getpid` case has a 2.7 ns delta. Subtracting
those cases is a rough scale comparison, not a measured causal decomposition
or a prediction of a repaired image's ratio. Entry replacement does not
require the stock probe tests. The rebuilt image needs its own matched
measurement after emission changes; body growth and address formation remain
generic compiler targets. The application threshold is recorded in
[headroom-analysis.md](../../headroom-analysis.md), without subtracting an
unmeasured check-removal gain from it.

## Limits

- Five alternating pairs on a shared host. The entry case is tight, the fork
  case is not: [1.4020, 2.7613], so fork's magnitude is coarse and only its
  direction is firm. Fork also mixes scheduling and page-table work into one
  wall-clock window.
- Fork's 1.83 here against 1.93 in the previous cohort is a cohort difference,
  not a change in the image; both are the same two builds.
- Per-operation figures divide a boot median by the fixed operation count; they
  are a decomposition aid, not independent measurements.
- The instruction and address counts are static, from the same two images the
  boots ran.

## Evidence

`TREE/raw/specialization/imagecost/ic2-20261110/` (this cohort, four cases),
`ic-20261110` (the earlier three), `addressing.json` from `addressing.py`,
and `bodies.json` from `bodies.py`, all beside the two images in
`TREE/inputs/`. Queue job 290 at 25ffad63cd.
