# Smaller shared groups reduced repeated remainder text

**Question:** At 1/2/4/8 distinct callers, how much text does eight-step
sharing save against sixteen-step sharing and a sixteen-step inline baseline?
This follows the [single-caller width control](../loop-shared-group-width/analysis.md).

**Setup:** Twelve toy programs: one, two, four or eight global noinline
recurrences, each using inline sixteen-step groups, one shared eight-step
body, or one shared sixteen-step body. Remainders stay inline (4/2/1 for
eight-step, 8/4/2/1 otherwise). Each recurrence bounds count with `n & 127`,
uses an unsigned i32 countdown, and has a distinct seed XOR/result addition
inside its body. Every `x = x * 1664525 + 1013904223` update writes a volatile
field. Sharing is explicit prototype C, with no product compiler pass.

Clang/LLVM 18.1.3, O2, native x86/BPF v3. One-vCPU/4-GiB KVM on unchanged
canonical stock Linux 7.1.8 #10 (Oct 6 build), ordinary BTF scalar signatures,
stock verifier/JIT and unchanged limits. Each entry loads separately with
only its reachable functions and its own `.data` map. Public program metadata
exports actual loaded function names, translated slots and JIT bytes;
unused code in the combined ELF is excluded. Native object/linked and actual
JIT disassembly are retained. This control measures text and proof work,
without timing.

Each entry processes 256 volatile records, with four seeds and selectors
cycling evenly through its callers. Four count tables are zero, 15 (`small`),
112 (`groups`) and `i & 127` (`mixed`). Small counts execute eight-step calls
but no sixteen-step calls. Attach each BPF entry to raw getpid for one batch,
then detach; native entries run separately in guest user space. An independent
single-step oracle checks sums, final fields and unchanged inputs.

**Result:** All twelve programs passed stock verification (`rc=0`; saved
`errno=22` on success has no failure meaning). All **96 checked batches**
matched: 48 BPF / 48 native, four tables per program.

| Callers | Inline JIT bytes / slots | Eight-step JIT bytes / slots | Sixteen-step JIT bytes / slots |
|---:|---:|---:|---:|
| 1 | 900 / 147 | 595 / 99 | 941 / 152 |
| 2 | 1,709 / 280 | 904 / 156 | 1,436 / 238 |
| 4 | 3,312 / 540 | 1,507 / 264 | 2,411 / 404 |
| 8 | 6,546 / 1,060 | 2,741 / 480 | 4,389 / 736 |

Each inline recurrence is 789 bytes / 127 slots; eight-step recurrence
289 / 51 plus one helper 195 / 28; sixteen-step recurrence 475 / 80 plus
one helper 355 / 52. Entry text matches within each three-way comparison:
111/131/156/234 bytes at 1/2/4/8 callers. All distinct recurrences remain
in their loaded closures; sharing did not merge them.

Eight-step saves `186*N + 160` JIT bytes against sixteen-step sharing:
346/532/904/1,648 bytes. At eight callers, this is **37.5%** of sixteen-step
text. Each caller's shorter inline remainder contributes 186 bytes; the
smaller helper contributes 160 once. Against the sixteen-step inline
baseline, savings are `500*N - 195` bytes: 305/805/1,805/3,805. Sixteen-step
sharing saves `314*N - 355` bytes, becoming smaller at two tested callers.
These coefficients belong to this fixture/compiler. The eight-step result
changes width and sharing together; it does **not** establish the sharing-only
break-even against an eight-step inline body, which was not built here.

| Callers | Processed inline / eight / sixteen | Total states inline / eight / sixteen | Peak, all three |
|---:|---:|---:|---:|
| 1 | 3,030 / 2,742 / 2,773 | 38 / 39 / 38 | 30 |
| 2 | 13,047 / 12,444 / 12,468 | 566 / 567 / 567 | 74 |
| 4 | 26,388 / 25,138 / 25,162 | 1,111 / 1,114 / 1,112 | 128 |
| 8 | 39,434 / 36,941 / 37,007 | 2,406 / 2,413 / 2,407 | 232 |

Processed limits remain 1,000,000. Eight-step processes 31/24/24/66 fewer
instructions than sixteen-step, while total states rise by 1/0/2/6.
Peak states match within each caller count. More callers also change entry
dispatch, so cross-count comparisons do not isolate callee verification.
All 65 emitted ELF functions have zero BPF stack sizes; machine frames
remain. Actual JIT retains 31 static update stores per inline recurrence,
seven/eight per eight-step recurrence/helper, and fifteen/sixteen for
sixteen-step. These are static code sites, not observed dynamic store events.

**What it teaches:** Group width affects both one helper and the inline
remainder repeated in each caller. Count the complete loaded text; smaller
text can still explore more states. Added loop calls and runtime cost need
separate measurement. Aggregate checks do not prove every input, dynamic
store, fault or concurrent observation. No WK gain, Linux-function speed,
cross-entry sharing or product width policy follows.
[Lesson](../../../../../archive/lessons/px2-group-width-reuse.md).

**Data/raw:** [results.csv](results.csv) (12 rows),
[comparisons.csv](comparisons.csv) (12), [checks.csv](checks.csv) (96),
[functions.csv](functions.csv) (65); together **14,567 bytes**.
[Raw](../../../../../results/proto-loop-group-width-reuse-20261010): about 4.0 MiB
compressed sources/commands, IR, objects, loader, native/JIT code, complete
KVM serial/archive, stock logs and checked outputs. Uncompressed build files
remain until this analysis and extracts are pushed; compressed evidence
remains thereafter. Canonical IR/BTF/image stay in place. One small KVM run;
no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-group-width-reuse/run.py --out results/proto-loop-group-width-reuse-NEW --iterations 256
python3 experiments/proto/archive/loops/loop-group-width-reuse/extract.py --out results/proto-loop-group-width-reuse-NEW --csv-dir experiments/proto/archive/loops/loop-group-width-reuse
```

**Next:** With eight-step inline and shared bodies at the same width, what
is the sharing-only text break-even at 1/2/4/8 distinct callers?
