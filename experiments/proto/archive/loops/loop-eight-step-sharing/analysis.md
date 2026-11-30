# Eight-step sharing saved text from two tested callers

**Question:** With inline and shared bodies both eight steps wide, what is
the sharing-only text break-even at 1/2/4/8 distinct callers?
The [previous control](../loop-group-width-reuse/analysis.md) changed width
and sharing together when comparing eight-step sharing to inline code.

**Setup:** Eight toy programs: one, two, four or eight global noinline
recurrences, with eight inline updates per loop iteration or one common
global noinline eight-step helper. Both forms bound count with `n & 127`,
use an unsigned i32 countdown (at most 15 iterations), and inline 4/2/1
remainders. Every `x = x * 1664525 + 1013904223` update writes a volatile
field. Each recurrence has its own seed XOR and result addition inside its
body; a finite entry selector reaches every caller. Sharing is explicit
prototype C, with no product compiler pass.

Clang/LLVM 18.1.3, O2, native x86/BPF v3. One-vCPU/4-GiB KVM on unchanged
canonical stock Linux 7.1.8 #10 (Oct 6 build), ordinary BTF scalar signatures,
stock verifier/JIT and unchanged limits. Each entry loads separately with
its reachable functions and its own `.data` map. Public program metadata
exports actual loaded functions, translated slots and JIT bytes; unused
code in the combined ELF is excluded. Native object/linked and actual JIT
disassembly are retained. This control measures text and proof work,
without timing.

Each entry processes 256 volatile records, four seeds and selectors cycling
evenly through its callers. Four count tables are zero, 15 (`small`), 112
(`groups`) and `i & 127` (`mixed`). Attach each BPF entry to raw getpid for
one batch, then detach. Native entries run separately in guest user space.
An independent single-step oracle checks sums, final fields and unchanged
inputs.

**Result:** All eight programs passed stock verification (`rc=0`; saved
`errno=22` on successful loads has no failure meaning). All **64 checked
batches** matched: 32 BPF / 32 native, four tables per program.

| Callers | Inline JIT bytes / slots | Shared JIT bytes / slots | JIT bytes saved |
|---:|---:|---:|---:|
| 1 | 554 / 94 | 595 / 99 | −41 |
| 2 | 1,017 / 174 | 904 / 156 | 113 |
| 4 | 1,928 / 328 | 1,507 / 264 | 421 |
| 8 | 3,778 / 636 | 2,741 / 480 | 1,037 |

Sharing becomes smaller at **two tested callers**. Each inline recurrence
is 443 JIT bytes / 74 slots; each shared recurrence 289 / 51, plus one
helper 195 / 28 per program. Entry text matches within each pair:
111/131/156/234 bytes at 1/2/4/8 callers. All distinct recurrences remain
in the loaded closures. Measured savings are `154*N - 195` JIT bytes and
`23*N - 28` slots; at eight callers, JIT text falls **27.4%**. The
coefficients and threshold belong to this body/compiler, and exclude
allocation padding and metadata.

The previous run's sixteen-step inline baseline used 900 bytes with one
caller, against 595 for eight-step sharing. This run's eight-step inline
baseline uses 554 against the same 595. The apparent 305-byte saving
against the wider baseline does not establish a saving from sharing alone.

| Callers | Processed inline / shared | Total states inline / shared | Peak, both |
|---:|---:|---:|---:|
| 1 | 3,045 / 2,742 | 38 / 39 | 30 |
| 2 | 13,089 / 12,444 | 567 / 567 | 74 |
| 4 | 26,455 / 25,138 | 1,112 / 1,114 | 128 |
| 8 | 39,602 / 36,941 | 2,410 / 2,413 | 232 |

Processed limits remain 1,000,000. Sharing reduces processed work in each
pair, but total states rise by 1/0/2/3. Peak states match. Across caller
counts, entry dispatch also changes, so those comparisons do not isolate
callee verification. All 42 emitted ELF functions have zero BPF stack sizes;
machine frames remain. Actual JIT retains 15 static update stores per
inline recurrence, seven per shared recurrence and eight in its helper.
These are static code sites, not observed dynamic store events.

**What it teaches:** A width-matched comparison separates sharing from
grouping. Smaller groups alone had made the earlier one-caller comparison
look favorable; sharing the eight-step body itself needs reuse here.
Count complete loaded text, verifier work/states and execution costs
separately. No cycles, Linux-function speed, WK gains, cross-entry sharing
or product policy follow. Aggregate checks do not prove every input,
dynamic store, fault or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-eight-step-sharing-break-even.md).

**Data/raw:** [results.csv](results.csv) (eight rows),
[savings.csv](savings.csv) (four), [checks.csv](checks.csv) (64),
[functions.csv](functions.csv) (42); together **9,629 bytes**.
[Raw](../../../../../results/proto-loop-eight-step-sharing-20261010): about 3.7 MiB
compressed sources/commands, IR, objects, loader, native/JIT code, complete
KVM serial/archive, stock logs and checked outputs. Uncompressed build files
remain until this analysis and extracts are pushed; compressed evidence
remains thereafter. Canonical IR/BTF/image stay in place. One small KVM run;
no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-eight-step-sharing/run.py --out results/proto-loop-eight-step-sharing-NEW --iterations 256
python3 experiments/proto/archive/loops/loop-eight-step-sharing/extract.py --out results/proto-loop-eight-step-sharing-NEW --csv-dir experiments/proto/archive/loops/loop-eight-step-sharing
```

**Next:** At the same eight-step width with eight distinct callers, what
hardware-cycle cost does sharing add versus inline code in KVM?
