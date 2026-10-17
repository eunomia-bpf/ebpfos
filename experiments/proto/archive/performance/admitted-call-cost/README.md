# Per-call costs of admitted Linux utility bodies

## Question

What does an admitted eBPF version cost relative to its original native body,
and which part comes from code generation, checks, native calls or loop state?
The earlier [code-quality control](../code-quality/README.md) timed one leaf;
this study compares **21 complete source bodies and three additional BTF
call regions**, with matched controls and single-call tails. It is a varied
sample, not the twenty hottest BusyBox functions.

## Setup

C++ [shape.cpp](shape.cpp) clones 21 selected canonical Linux LLVM bodies.
The original algorithms compile to x86-64 for a native kernel module and to
BPF for the comparison. The native versions retain ordinary source calls to
the resident kernel's `gcd` and `intlog2`; compiled callers use typed kfunc
entries to those same functions. The three extra regions are the existing
ramfs read/seek/fsync calls, not complete compiled VFS callers. Native controls
call their original `file->f_op` fields. Target bodies remain native code.

Separate native and compiled KVM boots use four vCPUs/1 GiB; the controller is
pinned to vCPU 0. Both use Linux **7.1.8-00269-gb809cfaaf37b-dirty #63**,
GCC 13.3.0/binutils 2.42, image SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The extracted native bodies and BPF use LLVM **18.1.3**, BPF **v3**.
This historical diagnostic image is distinct from current WK and pristine
upstream. Checks, JIT and budgets are unchanged; no whole-image batch runs.

Four deterministic input cohorts include string lengths 0/8/32/64, equal and
case-different comparisons, searches without a match, space prefixes, boolean
success/error inputs, and scalar/zero cases. The scalar words span
18/127/2,097,168/4,294,967,280, with exponents 0/3/5/12; source parameter widths
still apply. These are defined C inputs, not an observed BusyBox distribution;
the BCD inputs are not restricted to decimal digits. Full construction is in
[control.cpp](control.cpp). Each invocation resets mutable PRNG/output data
and loop phase as needed, outside the body but inside both matching timing
and empty-control windows. Integer result bits, normalized pointer results,
final scalar outputs and owned-buffer hashes match the separate native run.

Timing brackets are inside the kernel, using the same `kvm-clock` nanosecond
clock through `ktime_get_ns`/`bpf_ktime_get_ns`. Loading, map updates, test-run
transport, fixture acquisition and target lookup are outside the bracket.
There are 127 single-call trials, plus 31 windows of 32 calls; linear BTF
scan controls use 63 single-call trials only. Each form has three separately
loaded resident copies. Trial order rotates, and real/empty precedence
alternates. No sample or outlier is removed.

Every admitted program receives normal verification. Private helpers retain
caller facts; step helpers and the guarded frame entries carry their actual
BTF descriptions. This is admission for the stated private-frame fixture,
not current WK's original public argument contracts or full call closure.

## Result

All **52 forms / 156 timed loads** admit, maximum **40,012 processed
instructions**, unchanged **1,000,000** limit. There are **30,336 native and
190,344 BPF timing windows**, containing 107,424/660,240 completed source
invocations plus matching empty-control calls. All single-call results,
batch sums and final owned payloads match; there are zero comparison errors,
read faults or budget exhaustions. Intermediate batch effects are not
individually recorded.

The following is cohort 3 (64-byte strings where applicable). Hot ns/call is
the median 32-call window divided by 32, including its loop and amortized
clock bracket. The BPF column is the median of three copy medians. Single-call
columns are observed bracket p50/p99, including timer/preparation cost; BPF
p99 pools 381 calls, native p99 uses 127. They are empirical tails, not bounds.
All four cohorts, per-copy spreads, empty controls and paired net estimates
are in [latency.csv](latency.csv) and [comparison.csv](comparison.csv).

| Function | Native hot ns/call | BPF hot ns/call | Native single p50/p99 ns | BPF single p50/p99 ns |
| --- | ---: | ---: | ---: | ---: |
| `hex_to_bin` | 3.8 | 5.9 | 40/50 | 60/310 |
| `_bin2bcd` | 3.4 | 5.3 | 50/60 | 70/240 |
| `_bcd2bin` | 3.1 | 4.7 | 40/50 | 60/130 |
| `int_pow` | 6.2 | 13.1 | 50/70 | 110/280 |
| `prandom_u32_state` | 5.3 | 7.8 | 40/60 | 70/210 |
| `kstrtobool` | 3.8 | 9.1 | 40/140 | 80/210 |
| `lcm` | 8.4 | 11.6 | 80/210 | 90/590 |
| `lcm_not_zero` | 7.8 | 11.9 | 50/100 | 90/160 |
| `intlog10` | 6.2 | 8.8 | 60/90 | 80/530 |
| `strlen` | 23.8 | 884.4 | 70/100 | 1000/1850 |
| `strnlen` | 42.2 | 900.6 | 80/100 | 1010/1240 |
| `strcmp` | 42.2 | 1769.1 | 80/120 | 1920/8000 |
| `strncmp` | 62.2 | 1747.8 | 100/130 | 1890/2360 |
| `strchr` | 42.5 | 920.3 | 80/90 | 1040/1370 |
| `strrchr` | 42.5 | 920.3 | 100/140 | 1020/1400 |
| `strncasecmp` | 139.7 | 2101.9 | 190/210 | 2240/35330 |
| `skip_spaces` | 29.1 | 923.4 | 70/120 | 1040/1570 |
| `strspn` | 101.2 | 2417.8 | 140/250 | 2720/3650 |
| `strcspn` | 108.4 | 2812.2 | 150/190 | 3040/11040 |
| `strnchr` | 43.4 | 1279.4 | 80/170 | 1440/1840 |
| `strpbrk` | 108.4 | 2704.7 | 150/210 | 2920/3700 |
| `vfs_read: read region` | 15.9 | 1105.3 | 150/260 | 1260/3570 |
| `vfs_llseek: seek region` | 14.4 | 739.7 | 70/190 | 870/2190 |
| `vfs_fsync_range: fsync region` | 12.8 | 860.6 | 40/170 | 970/10590 |

Tiny functions are near the measurement floor: paired empty-control subtraction
leaves native `_bcd2bin` at -0.3125 ns/call in this cohort. That is noise/control
shape, not negative execution time. Negative samples remain in the CSV. The
raw small-function ratios are not precise prices for their arithmetic.

## Attribution and compiler changes for RT/WK

The following savings are **paired implementation contrasts**, not an additive
breakdown of each call. They include layout/register changes between loaded
forms; [attribution.csv](attribution.csv) retains all copies/cohorts and middle
halves. Ranges below are the cohort-3 per-copy medians.

- **BTF discovery and binding:** replacing repeated symbol/BTF scans with the
  existing immutable index saves **5.832–5.852 ms/call**. The indexed entries
  still check complete prototypes on every call. Binding the three known
  fixed targets instead saves another **734–1,191 ns/call**. Those bound
  entries call only their named target, with ordinary typed BPF arguments;
  they do not follow an unchecked pointer. Prioritize resolving metadata at
  publication and direct binding where source target closure, type and
  lifetime permit it, with rebinding on updates. Arbitrary dynamic pointers
  still need their checks.
- **Checked byte access:** both variants check the same encoded position and
  256-byte fixture range. Replacing `bpf_probe_read_kernel` with a direct,
  range-checked BPF load saves **568–1,401 ns/source call** across twelve
  string functions. This removes a diagnostic read helper, not a required
  safety check. Carrying real pointer type/extent/lifetime facts into source
  loads is the compiler change that can make those direct loads legal in
  the product. The fixture's position adapter is not that general rule.
- **Saved loop state:** using a single invocation with stock `may_goto`
  instead of finite returning steps saves **341–882 ns/call** on four loops.
  The comparison includes record accesses, phase dispatch, calls, the driver
  budget and a pending-return counter. It does not isolate RAM stores alone.
  The saved records use **128/168 bytes**; the common frame reserves 1,848 bytes including input buffers and observations. Grouping sixteen steps reduces pending
  driver returns from **84/127/64/127 to 5/7/4/7** in this cohort, but savings
  vary **-13 to +330 ns/call**. Recover proven bounds and keep values in SSA
  where possible; otherwise save only values live at the cut and group steps
  when measured worthwhile. A timeout is not an equivalent replacement for
  arbitrary Linux input: the unsplit controls return an explicit error on
  budget exhaustion. No universal non-exhaustion is inferred here.
- **NULL checks:** `prandom_u32_state` and `kstrtobool` have an inserted guard
  on the generated frame pointer. Their input objects contain the check;
  after normal loading, the JIT bodies match their plain versions except
  for the address-dependent return jump, which resolves to the same target.
  [null-guards.csv](null-guards.csv) records all six comparisons. We therefore
  do **not** price a retained NULL branch from these results. The measured
  contrasts straddle zero. Preserve caller non-NULL facts; this does not
  justify deleting checks on actually nullable kernel objects.
- **Native calls and JIT code:** `lcm`, `lcm_not_zero` and `intlog10` cost
  **8.8–11.9 ns/call** in the hot BPF windows versus **6.2–8.4 ns** natively.
  Their differences include the scalar boundary, argument loads and generated
  code; no control isolates only the kfunc call. For the three scalar leaves,
  JIT bodies are **99/59/48 bytes**, versus native wrappers **61/25/18**.
  JIT entry sequences and arithmetic selection contribute code, but these
  timings do not isolate a register allocator or instruction-selection price.
  [code.csv](code.csv), [jit-shape.csv](jit-shape.csv) and retained disassembly
  distinguish body/helper/driver text. Inlining small calls within a component
  and compiling admitted native callees can remove boundaries, subject to
  ordinary proof limits; this study does not measure those product changes.

A fixed-target BPF entry can be cheaper than the native operation-pointer
control: their call shapes differ, and the native module uses indirect-call
thunks. This is not a claim that the BPF implementation of the callback body
is faster; those bodies remain native in both arms.

## Exact measured compiler shapes

Original LLVM arithmetic and exits remain in cloned bodies, with noinline
call boundaries for this experiment. Source string pointers use private
encoded positions, 0x1000/0x2000 plus offset, mapped to two owned buffers.
Both byte-reader variants reject positions outside their 256-byte range.
The source constant character table stays a read-only BPF map. Allocation
promises are removed from encoded-position GEPs; the refined recipe emits
all 32 affected objects byte-for-byte identically to the timed ones. These
adapters prove no arbitrary kernel-object pointer/lifetime contract.

The four loop cuts reuse [the existing C++ cut](../../loops/integer-parser-verified-steps/README.md):
spill cross-block values/PHIs into eight-byte cells, phase in cell 4, completed
result in cell 5, and returning steps at taken back edges. A compiled driver
re-enters steps in the same invocation, with the stock budget error exit.
State is already resident; it is not copied through userspace per step.
[resumption.csv](resumption.csv) records actual pending-return counts.
The global frame guards return -EFAULT; budget exits return -ETIMEDOUT and
record exhaustion. The two error policies are diagnostic interfaces, not
new Linux return conventions.

## What it teaches

The largest measured avoidable costs are repeated BTF discovery, per-byte
native read helpers, and saved-state/resume machinery. A single slowdown
factor would conceal them and overstate tiny-function precision. RT should
use the per-kind costs and copy spreads, then add its actual component entry,
ownership and publication path. WK should use these controls to prioritize
pointer-proof preservation, source bounds and closed typed call binding;
there is no new WK admission count or whole-kernel speed claim.

No product/kernel/verifier/JIT change, new KOperation, whole-image run or
native fallback is introduced. The timed BPF body calls exclude component
entry and test-run transport. These private owned inputs and bounded checks
establish neither complete Linux semantics nor general workload p99 latency.

[Short analysis](analysis.md), [measurement](measurement.csv),
[24-entry comparison](comparison.csv), [all timings](latency.csv),
[controls](attribution.csv), [admission](admission.csv),
[functions](functions.csv), [code](code.csv), [JIT shape](jit-shape.csv),
[NULL guards](null-guards.csv), [resumption](resumption.csv),
[attempts](attempts.csv).
Compressed raw: `results/proto-admitted-call-cost-20261015-01/`.

A fresh build requires the matching existing #63 module-build tree and the
original frozen SC guard in `results/proto-btf-file-dispatch-20261015-10/`.
The current raw archive also retains those two small guard source files.
Canonical IR, BTF and image are read in place.

```sh
python3 experiments/proto/archive/performance/admitted-call-cost/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/performance/admitted-call-cost/run.py --out results/<fresh> --stage admit
python3 experiments/proto/archive/performance/admitted-call-cost/run.py --out results/<fresh> --stage native
python3 experiments/proto/archive/performance/admitted-call-cost/run.py --out results/<fresh> --stage compiled
python3 experiments/proto/archive/performance/admitted-call-cost/report.py --raw results/<fresh>
```
