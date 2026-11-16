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

## Symbol-load folding execution controls, November 16

Question: does the generic AOT JIT folding in kernel 8630c440b1 emit and
execute each scalar width and sign extension correctly, while keeping the
ordinary distinct-register shape? This is a focused correctness item; the
isolation configuration's production body and paired workload follow-up is
recorded below, after the initial minimal-configuration control.

Setup: job 1120, actual parent 94a97bb21e, installed minimal-configuration
Native base (3,318,784 bytes, mtime 1794803103724498803), kernel 8630c440b1.
The shared compiler produces ordinary address models plus seven scalar loads
in kernel and PIC code models. Four vCPUs and 2 GiB run the real AOT exporter;
a second KVM boot executes those exported machine bytes, linked against a
controlled symbol provider, over 256 byte patterns. No kernel image/base was
produced. Exported objects and all original compiler inputs remain raw.

The source leaf naturally assigns the address to r1 and the result to r0.
The optimization deliberately folds only an address overwritten by its load;
that ordinary compiler output therefore retains LEA plus load. Fourteen
separate fixtures explicitly coalesce the temporary address into r0 in the
four-instruction leaf. Each records before/after instruction bytes and the
register change. These are controlled JIT inputs, not a claimed LLVM register
allocation improvement. The original fourteen scalar outputs remain separate
controls. Four additional address/literal controls complete the run.

| Scalar width / extension | Original compiler form, bytes | Explicit in-place fixture, bytes | Export and execution |
| --- | ---: | ---: | --- |
| unsigned 8 | 51 | 46 | Pass, both code models |
| unsigned 16 | 51 | 46 | Pass, both code models |
| unsigned 32 | 49 | 45 | Pass, both code models |
| unsigned 64 | 50 | 46 | Pass, both code models |
| signed 8 | 51 | 47 | Pass, both code models |
| signed 16 | 51 | 47 | Pass, both code models |
| signed 32 | 50 | 46 | Pass, both code models |

All 32 variants export with no load/body error and execute with return code
zero. Fourteen original scalar forms retain the address LEA; fourteen explicit
in-place forms contain one RIP-relative load with the correct PC32 relocation
and load offset. The literal remains literal, and the small-address form keeps
its existing relocation. The machine-byte execution prints `exported address
and load execution matched` after all comparisons. Counts here describe test
fixtures, not measured kernel coverage.

Failed attempts remain in address-load-results.csv and raw. Job 1118 exported
all 18 original fixtures but stopped on the mistaken expectation that the
compiler's distinct-register leaf would fold. e12be9aca9 corrects the control
population, keeping fallback and explicit in-place inputs separate, and
resolves the shared compiler tool paths once before parallel fixture builds.
Job 1119 passed export/disassembly for all 32 but stopped before execution on
a missing tempfile import. Follow-up 94a97bb21e supplies that import; job 1120
completed both stages in ten seconds.

Conclusion and limits: the existing in-place JIT fold and ordinary fallback
are exercised on actual exported bytes for these widths, extensions and
nonzero offsets. The explicit coalescing fixture supplies no evidence that
LLVM picks that allocation in production. It also does not test every incoming
branch/recovery entry, weak/GOT reference or NativeSequence. Their ordinary
encoders remain in production. This result establishes no workload speedup,
current isolation ratio or additional production optimization by itself.

Job 1130 repeats these same 32 controls on the restored isolation Native
base after producer 1125, actual parent 037917dc40 / kernel 8630c440b1.
Export and execution both return zero in nine seconds. The same widths,
nonzero offsets, original fallback leaves and explicit coalescing fixtures
retain their scopes above. The production special-instruction comparison
also completes; its raw differences remain diagnostics, not a proof of
semantic equivalence. The separate ten-pair application measurements are in
[the performance analysis](../../../../perf/attribution/analysis.md): median
throughput cost ratios are nginx 1.130637, Redis SET 1.099860 / GET 1.094718,
and SQLite 1.018964. They measure this installed image against its own
Native, with individual vCPU pinning. Changed pinning and host exposure
prevent attributing differences from historical cohorts to this fold alone.
Raw: TREE/raw/attribution/20261116-symbol-load-optimization/address-loads
and the adjacent bodies directory; all previous failed attempts remain.
