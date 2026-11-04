# Rejected time-component loads with accepted BusyBox input

The existing compiled C loader retains an active old time component and an
accepted BusyBox request when the stock verifier rejects its replacement.
After a valid retry, the request survives cancellation, partial publication
rollback and layout migration, executes once in the new version and receives
one acknowledgement. Both separate native/eBPF guests pass all eight trials.
The fresh preceding-arrival regression also passes both guests. Runtime C and
all five admitted executable sections remain unchanged from the preceding step.

## Component and failure schedule

The component remains Linux's exported `set_normalized_timespec64`, WK row
6180: one closure-complete BusyBox-path source function owning the two fields
it writes in its caller's time record. The preceding
[selection](time-component-analysis.md), [registration](time-effects-analysis.md),
[layout](time-layout-analysis.md) and [arrival](time-arrivals-analysis.md)
records describe its direct source call, private entry contracts and limits.
The native guest runs the unchanged original function extracted alone from
the canonical Linux IR, retaining its original normalization loops. The eBPF
guest runs WK's prepared function through the retained project compiler passes.
Its two source versions use 16/24-byte owned layouts and the existing
BTF-generated forward/reverse migrations. One BPF object contains each version's
entry and source subprograms; their actual owned map descriptors are retained
across loads. Policy remains C compiled to verified eBPF. C++ prepares ELF/BTF,
supplies diagnostic load inputs and observes transitions; Python runs guests
and extracts reports. No new kernel service or KOperation is added.

Each of eight trials now holds the old source call after its writes, closes
entries and accepts the actual sixteenth FIFO request from the BusyBox group
before replacement preparation/loading. The C++ diagnostic changes only the
first instruction of an unpublished load input: even trials use opcode `0xff`;
odd trials read uninitialized `r9` into `r0`. The real compiled loader invokes
stock program loading and returns `-EINVAL`/`-EACCES`. Raw verifier logs show
`unknown opcode ff` at zero processed instructions or `R9 !read_ok` at one.
The native oracle's C loader invokes the same real kernel operation separately.
The rejected candidate never executes.

All bytes of the owner prefix before its load description remain equal across
rejection and restoration. This includes reference ownership, handle allocation,
entry bindings, execution holders, registration and migration journals, and
accepted input. Both complete owned records remain byte-identical; the old
program descriptor still returns real program information. The candidate has
no handle or prepared state and does not consume a handle. Restoring the exact
emitted first instruction admits the valid candidate, advancing the handle
once, while the old executing holder and accepted scalar input remain intact.

The existing compiled policies then run unchanged: old calls must finish;
pending old selections must relinquish their frames before migration; copied
cancellation and failure after the first registration update preserve current
state and accepted input; reverse migration refuses a nonzero reserved prefix
before writing; both entry routes and the new layout publish in one epoch;
old program descriptors close only after drain. The retained input selects the
new registration, executes once and completes its real frame and input together.
Stale claims, duplicate completion and executing deferral still refuse.

## Executed runs and comparisons

- [rt-time-load-failure-20261013-01](../../results/rt-time-load-failure-20261013-01/):
  separate native/eBPF guests pass with zero control/workload errors. Each has
  eight stock rejected loads, nine successful loads/publications/closes,
  160 original source calls, eight held calls and eight accepted/deferred/
  completed/acknowledged FIFO operations. The preceding 237 expected lifecycle
  refusals, eight partial rollbacks and four reverse refusals remain unchanged;
  rejected loads are counted separately. Final completed value -99/999999999
  survives removal of both code versions.
- [rt-time-load-failure-arrivals-regression-20261013-01](../../results/rt-time-load-failure-arrivals-regression-20261013-01/):
  host-only failure before compilation/KVM because WK retired
  `184705Z/units/6180.bc.gz`. The traceback and source snapshots remain compressed.
  Its empty work archive has zero file members; expanded retirement occurs only
  after this evidence is pushed.
- [rt-time-load-failure-arrivals-regression-20261013-02](../../results/rt-time-load-failure-arrivals-regression-20261013-02/):
  the runner now defaults to the preceding RT run's compressed selected IR.
  Its decompressed 11,404 bytes equal the captured WK input exactly, SHA256
  `6bfa3475616ac48039068cb6891eb09c2550732980462aaad3d8b92a2fd9712b`.
  Both fresh preceding-arrival guests pass; all nine histories and all five
  executable sections equal `rt-time-arrivals-20261013-02`. No new cohort is
  substituted. The existing [input-lifetime lesson](../../archive/lessons/canonical-inputs-tmp.md)
  records this recurrence.

[extract_time_load_failure.py](extract_time_load_failure.py) emits fifteen
adjacent `time-load-failure-*.csv` tables, largest 666,177 bytes. Its **54**
comparisons include eleven complete fresh failed-load streams, nine complete
fresh/retained preceding-arrival streams, eight unchanged lifecycle streams,
all 215 preceding input observations plus eight explicit load-retry observations,
ten unchanged executable comparisons, ten unchanged generated migration/source
relayout/BTF-contract comparisons, four exact selected-IR comparisons and the
unchanged BusyBox producer. The new 32-row failure table retains complete owner
prefixes and owned/input bytes before rejection, after rejection, after exact
instruction restoration and after valid loading. Only descriptor numbers are
normalized in owner histories; actual program/map IDs are separate evidence.
The extractor checks rejection diagnostics, unchanged handles/state/storage,
valid retry, mathematical normalization and complete 128-request coverage.
These finite executions do not prove all possible concurrent schedules.

## Admission and measurement

All four guests use four-vCPU/1 GiB KVM with the same Linux 7.1.8 L1 image reused
in place, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Clang/LLVM 18.1.3 compiles fresh policy C using the retained project pipeline
from `rt-vm-registered-direct-20261013-02`, rather than claiming the concurrently
changing current compiler. Canonical native IR, BTF and images are never copied.
The manager takes 7,734 verifier work; source components retain 141 slots,
three function records and 1,572/1,573 work. Every recorded limit remains
1,000,000, including rejected loads. Each guest obtains nine distinct loaded
program IDs and retains the same two owned map IDs across epochs.

Medians over the eight failed-load replacements:

| Operation | Separate native oracle | Compiled runtime |
|---|---:|---:|
| Preparation, rejected load, valid load and selection | 40.852 ms | 42.689 ms |
| Rejected load transport | 518.316 us | 678.471 us |
| Successful generated copy | 1.446 us | 31.070 us |
| Layout and entry publication | 1.705 us | 31.165 us |
| Detached retirement | 74.568 us | 106.470 us |
| Final closed interval through publication/retry | 388.834 us | 863.580 us |
| Ordinary source entry, 128 calls | 0.350 us | 20.140 us |

Publication timing ends before CSV output. The final closed interval starts
with the later reclose after cancellation; it excludes the earlier held-call
load/retry interval. Management transport, clock and scheduling costs remain;
the ordinary compiled measurement includes `BPF_PROG_TEST_RUN`. These figures
are observations, not an isolated instruction cost, speed ranking or latency
bound. All admitted executable sections are unchanged, so this added failure
schedule introduces no lookup, scan or switching counter in ordinary source
calls. Raw output and work archives remain compressed.

Native-kernel traces observe 3,627/3,957 original export calls during the new
native/compiled BusyBox workloads. Those are native Linux activity; the FIFO
requests exercise private compiled component entries. Live Linux syscall
replacement remains zero, the privately tested BusyBox-path source count stays
three and WK admission counts do not change. Complete real caller/type-user/
object/alias/producer closure, live entry routing, pointer payloads, source wait
continuations and registration idioms, fixed bootstrap replacement and physical
storage reclamation remain open.
