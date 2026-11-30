# Reusing one effectful group across distinct recurrences

**Question:** Does sharing a sixteen-step body across several recurrences
save text where sharing it for one recurrence
[did not](../loop-volatile-inline-remainders/analysis.md)?

**Setup:** Eight toy programs: one, two, four or eight distinct global
noinline recurrences, each with either inline updates or one common global
noinline sixteen-step helper. Remainders stay inline. Every recurrence
bounds count with `n & 127`, uses an i32 countdown and computes
`x = x * 1664525 + 1013904223`, writing a volatile field after each update.
Each caller applies its own seed XOR and result addition inside its body,
so the bodies differ. A finite selector in the entry reaches every caller.
The body sharing is explicit prototype C, not a product compiler pass.

Clang/LLVM 18.1.3, O2, native x86 and BPF v3. One-vCPU/4-GiB KVM on
unchanged canonical stock Linux 7.1.8 #10, stock verifier/JIT and ordinary
BTF scalar signatures. Load only these eight fixtures. Public loaded
function metadata identifies the actual closure, translated slots and
JIT bytes; unused code in the combined ELF is excluded from the counts.
Native object/linked and actual JIT disassembly are retained.

Each entry processes 256 volatile records with four seed values and
selectors cycling evenly through its callers. Counts are zero, 15, 112 or
`i & 127`. A raw getpid tracepoint executes each BPF batch, then detaches.
Native entries run separately in user space. An independent single-step
native oracle supplies batch sums and final fields; all inputs are checked
unchanged. This control measures text and verifier work, without timing.

**Result:** All eight programs passed stock verification (`rc=0`; saved
`errno=22` on success has no failure meaning). All **64 batch sums and final
fields** matched: 32 BPF / 32 native, four distributions per program, with
unchanged inputs. These are aggregate checks, not per-input comparisons,
full input coverage or observed dynamic store events.

| Distinct callers | Inline JIT bytes / slots | Shared JIT bytes / slots | JIT bytes saved |
|---:|---:|---:|---:|
| 1 | 900 / 147 | 941 / 152 | −41 |
| 2 | 1,709 / 280 | 1,436 / 238 | 273 |
| 4 | 3,312 / 540 | 2,411 / 404 | 901 |
| 8 | 6,546 / 1,060 | 4,389 / 736 | 2,157 |

Sharing saves text starting at **two tested callers**. Each inline
recurrence is 789 JIT bytes / 127 slots; each shared recurrence is
475 / 80, plus one helper of 355 / 52 per loaded program. Entry bytes
match within each pair (111/131/156/234 for 1/2/4/8 callers). Thus the
measured savings are `314*N - 355` JIT bytes and `47*N - 52` slots for
these four cases. The coefficients and threshold belong to this fixture.
With eight callers, total JIT text falls 33.0%.

| Callers | Processed inline / shared | Total states inline / shared | Peak, both |
|---:|---:|---:|---:|
| 1 | 3,030 / 2,773 | 38 / 38 | 30 |
| 2 | 13,047 / 12,468 | 566 / 567 | 74 |
| 4 | 26,388 / 25,162 | 1,111 / 1,112 | 128 |
| 8 | 39,434 / 37,007 | 2,406 / 2,407 | 232 |

Processed limits stay at 1,000,000. Sharing reduces processed work in all
four pairs, but adds one total state in the multi-caller cases. Larger
selector trees also change entry verification, so comparisons across caller
counts do not isolate callee proof cost. All emitted BPF stack sizes are
zero; JIT functions still have machine frames. Loaded closures retain all
N distinct callers, one entry and, for shared variants, exactly one helper.

Disassembly retains 31 static update stores in each inline recurrence,
15 in each shared recurrence, and 16 in its helper. The shared body pays
its call and frame when groups execute; cycles were not measured here.
Sharing is within one loaded program. This result does not establish text
sharing between separately loaded entries or savings for arbitrary blocks,
Linux functions, pointer/resource-carrying calls or components.

**What it teaches:** The complete caller/helper text changes the answer.
A helper that adds text for one caller can save it when several distinct
callers reuse it, while text, verifier states and execution costs remain
separate measurements.
[Lesson](../../../../../archive/lessons/px2-loop-shared-body-reuse.md).
No WK gain, verifier change, kernel-wide speed or product rule follows.

**Data/raw:** [results.csv](results.csv) (eight rows),
[savings.csv](savings.csv) (four), [checks.csv](checks.csv) (64),
[functions.csv](functions.csv) (42); together 9,671 bytes.
[Raw](../../../../../results/proto-loop-shared-body-reuse-20261010): about 3.9 MiB
compressed sources/commands, IR, objects, native/JIT code, complete KVM
serial/archive, verifier logs and checked outputs. Originals remain until
this analysis and extracts are pushed; compressed evidence remains
thereafter. Canonical IR/BTF/image stay in place; no whole-image batch.

```sh
python3 experiments/proto/archive/loops/loop-shared-body-reuse/run.py --out results/proto-loop-shared-body-reuse-NEW --iterations 256
python3 experiments/proto/archive/loops/loop-shared-body-reuse/extract.py --out results/proto-loop-shared-body-reuse-NEW --csv-dir experiments/proto/archive/loops/loop-shared-body-reuse
```

**Next:** Does a common ELF helper share executable text across separately
loaded entry programs, or only within one loaded program?
