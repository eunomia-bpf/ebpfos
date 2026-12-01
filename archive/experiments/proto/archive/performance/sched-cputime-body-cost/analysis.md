# Accounting body measurements

Raw: `results/proto-sched-cputime-body-cost-20261015-01/`. Final KVM arms are
`16-native` / `17-compiled`, run sequentially: four vCPUs, 1 GiB, controller
on CPU0, actual `tsc` before and after. Both boot image SHA256
`619859bda69675d78991fa022c0634104d9592728974b0642097617aaa5a0d30`.
Clang/LLVM/LLD 18.1.3; native Linux 7.1.8 #6; unchanged U-image verifier/JIT and
1,000,000 processed-instruction limit. Native/compiled TSC calibrations are
2,199,944 / 2,199,950 kHz. Other workstreams share the host; no host isolation claim.

## Source and valid caller

WK123955Z has 198 own-body admissions / 548 compiled / 70 closed, compiler
`efb7374cf`, original admission image `2ce9c4a2248f`. The source archive is
borrowed in place. `cputime_adjust` is admitted but not closure-complete. Its
seven LLVM spill slots / 56 bytes are the largest in the complete inventory.
It has two native calls and one restoring division loop; it has no separately
saved continuation. The earlier object-construction prototype ran this body
only through the no-division filter and did not measure its direct body cost.

The native carrier is measurement infrastructure. It adds a misc device to
the original native aggregate, then uses Linux's existing link/boot tools and
U's retained BTF. All 19,925 existing executable-section prefixes / 4,183,909
bytes remain identical before final linking, including verifier/JIT code.
The original cputime and two lock bodies differ after linking only in bytes
covered by their original link relocations; their instructions are retained.
No original native function is recompiled or replaced with a model.

The carrier resolves native symbols, pins the BPF parent and patches static
calls outside measurement. It validates the non-root GLOBAL body's four-pointer,
void-return interface and `prev_cputime` pointee. The ordinary load caller uses
bpf_get_current_task_btf and its embedded prev_cputime at offset 1344. Every
source body remains independently checked. Its original two write rows retain
kernel type 58365, offsets 0/8, size 8; the outlined callee is pure arithmetic
and gains no write authority. The carrier supplies the same real object and
private scalar extents. It never calls the load-test entry.

For every source call, reset current.prev_cputime.utime/stime under its own
initialized lock, unlock, read TSC, call the selected original/compiled body,
then read TSC. Check the final source fields under the lock afterward. Save
and restore the preexisting task fields around each window. Preemption/IRQs
remain disabled over the short window. Input setup, reset/observation lock
calls, publisher mutex, binding and references are outside the timestamps.
The source's own two native lock calls remain inside. Activation adds no
per-call lookup, lock, reference operation or observer.

Nine deterministic conditions exercise the filter, each single-zero input,
small and 32-bit-edge products, a wide factor with a zero product high half,
two nonzero-high products, and the source monotonicity correction. Source
input word0 is stime, word1 utime, word2 runtime; previous/output fields are
utime at0 and stime at8. Final CSV labels match those physical layouts.
Every window's exact inputs, modular output checksums and final fields match
the separate native oracle, including near-maximum checksum wrap. Single-call
windows also check those large outputs without checksum wrap. This is nine
controlled accounting cases, not a representative scheduler workload.

## Exact compiler shapes

Baseline retains the complete original lowered body, including its source
checks, native calls, limb multiply and 64-step division. `divfast` recognizes
the exact restoring remainder/quotient recurrences, 63-to-0 bit index and
64-round exit; the loop must be pure and have only one live result. Before
entering, if high==0 and divisor!=0, compute low/divisor with BPF's normal
64-bit division; otherwise enter the original loop. No iteration is truncated.

`productfast` adds an earlier branch: if both actual multiply operands fit
32 bits and divisor!=0, compute `(a*b)/divisor` directly. Its guard skips the
limb product as well as the divider. To recognize this safely, clone the actual
pure high/low expression, mask the two symbolic inputs to32 bits, and require
LLVM simplification/known-bit analysis to establish both high==0 and
low==(a*b). A low-product-looking expression alone is insufficient. The
host controls deliberately corrupt each half and both refuse. They are compiler
diagnostics, not KVM execution evidence.

`outlined` keeps that small-operand path in the caller. Move the complete wide
product, high-zero divide and restoring loop into one GLOBAL, noinline callee:
three i64 inputs (two factors and divisor), one i64 return, no memory or native
calls. Caller values remain ordinary live variables; there is no external
saved state or resume entry. All other source loads/stores and locking keep
order. Both caller and scalar callee verify normally. `outline_control` moves
the same region without the small-operand branch, separating the standalone
outlining result from the combined change.

## Measurements and attribution

Twelve positive objects (four forms, three resident copies) admit at
7,942 / 10,254 / 10,475 / 10,451 processed instructions for baseline,
guarded, outlining-control and combined. Inlining the range path instead
rejects all three copies after **1,000,001** processed instructions. The
1,000,000 limit is unchanged. Outlining makes this valid optimization practical
without enlarging a proof or hiding bytecode structure. All body/helper BTF
records and ordinary verification remain present.

The 42,660 timed records contain 302,130 source calls. Every condition has
127 single-call windows and31 windows of32 calls per direction/copy. Each call
has its own ordered TSC pair; batching averages those intervals rather than
amortizing away the timer. Warmups and result references are not counted.
Clock/loop costs are not subtracted. Single-call timing is quantized around
10 ns; CSVs keep individual-call and averaged-window p99/max separately.
A p99 window mean is not an individual-call tail.

On the four zero-high arithmetic conditions, baseline medians182–198 ns fall
to32–34 ns with `divfast`, versus native27–30 ns. This 150–164 ns reduction
locates the dominant demonstrated cost in the software division. The no-divide
filter retains both native calls and source checks: baseline27.5 ns versus
native26.9 ns and same-guest control27.2 ns. It supplies no evidence of a large
activation/native-boundary penalty here; it does not isolate each call/check.

The combined small-operand path has30.3 ns medians on small, edge and monotonic
conditions, versus31.9–33.8 guarded. Its caller frame drops7 slots/56B to4/32B;
the helper has zero spill slots. Outlining alone has mixed timings and adds
about0.6 ns on two zero-high conditions. The combined change also skips limb
arithmetic, so its extra saving cannot be priced solely as three spills.
One combined copy is slower on small/edge cases; wide combined copies range
184–203 ns. All contrasts/outliers are retained. Wide medians remain184 ns
versus native31–33 ns: the full division loop still dominates there.

JIT parent bytes are baseline614, guarded654, outline-control360, combined420.
The scalar helper is304 bytes in both outlined forms; total compiled code
increases despite faster common cases. Native original is192 bytes. Native
callee-save pushes are not LLVM spill slots. Smaller caller frames do not
alone establish lower dynamic cost.

## Complete-set coverage and limits

The198-function inventory has13 spilling originals /26 slots /196B;
178 inserted NULL sites in122 functions;67 native-call sites in51 functions;
18 functions with natural loops. Twelve spill functions, fifty native-calling
functions and sixteen loop functions remain untimed. Reconciliation emits
62 historical scalar body bytecodes and20 task-reader/control ELFs from this
198-function archive: all82 match their previously measured forms exactly.
Those67 functions used other images/timing protocols and remain historical.
This study adds one current body;130 admitted originals remain untimed.

Across the measured evidence, repairing the generated divide is the largest
confirmed cost reduction. The earlier checked-task contract saves0.56–1.51 ns
in its separate experiment. Spills, checks, native calls and loop state cannot
be ranked globally from source counts or the absence of timings. A complete
198-body timing/ranking and two universally largest improvements remain open.
The source/helper changes and remaining hardware-wide-divide question go to
U/V/P in handoff.md. This fixture activates no real scheduler entry or set.

Early failures are retained: missing component/sleepable flags, then a generic
libbpf archive that did not transport the write rows. Using the image's matching
libbpf and normal source-write loader fixes setup; changing registration lists
was not the cause. A verbose-log ENOSPC masked the productfast complexity stop;
statistics-only logging exposes its actual unchanged-limit refusal. Earlier
image/run combinations are not mixed into final timings. Final checked source
reproduces all five measured/refused ELF objects byte for byte. Host API/debug
setup failures and all partial KVM receipts remain compressed.
