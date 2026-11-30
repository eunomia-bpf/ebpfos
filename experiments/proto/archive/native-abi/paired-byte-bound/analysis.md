# A byte bound leaves the masked equality loop unchanged

**Question:** Does making the equality loop's bound an unsigned byte too
remove its masked-copy cost while preserving the same 0–31 source work?

**Setup:** Eight programs: source bound unsigned 8/32-bit × ascending
caller masks `[1,3,7,15,23,31,47,63]` or reversed masks × static/global
linkage. The counter is unsigned byte in every case. Only the bound type
and its cast change. The callee masks count with 63, sets `pairs = count >> 1`,
and counts upward with `completed != pairs`. Each iteration applies two
unsigned 64-bit recurrence steps; an odd tail applies one more. The 0–31
bound is exactly representable in both types and the counter cannot wrap
before exit. These masks define toy semantics, not Linux limits.
Noinline; unrolling disabled; one shared call takes two 64-bit scalars.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes
getpid and compares against a native single-step recurrence.

**Result:** **No change in emitted code or proof cost.** All eight loaded
and matched **32,768 native cases** (4,096 each), covering odd/even/zero
counts, large raw inputs and four seeds. Input fields remain unchanged.
Statistics are identical across bound types:

| Linkage / caller masks | Processed instructions | Total / peak states | Maximum states/instruction |
|---|---:|---:|---:|
| Static / ascending | 569 | 24 / 22 | 5 |
| Static / descending | 13,077 | 199 / 186 | 4 |
| Global / either | 322 | 11 / 11 | 3 |

Both optimized callees retain an i8 counter PHI/increment, extend it to
i64, and compare against an i64 bound. BPF increments `w3`, copies to
`r6`, masks that copy with 255 and tests `r2 == r6`. The carried register
stays unmasked. No individual LLVM pass is attributed.

Both have **22 callee slots, 84 emitted/translated program slots and
427 JIT bytes**. Across bound types, callee bytes and caller bytes before
relocation match; static/global callee pairs match; loaded callee bytes
match emitted. All four named globals verify independently. No limit
reached (processed limit 1,000,000); complete level-one logs 101–169 bytes.
`rc=0` establishes load success despite stale saved errno 22.
Cycles and verification time unmeasured.

**What it teaches:** Narrowing a source bound does not establish a narrow
optimized comparison or remove the exit-test copy. The same expensive
static caller arrangement remains. [Lesson](../../../../../archive/lessons/px2-paired-byte-bound.md).
This is a control for [the preceding equality prototype](../paired-byte-equality/analysis.md),
with no product change or WK admission gain.

**Data/raw:** [results.csv](results.csv), eight rows/3,156 bytes, records
source types, IR widths, generated progress/tests, byte equality, proof
counts, sizes and native coverage.
[results/proto-paired-byte-bound-20261010/](../../../../../results/proto-paired-byte-bound-20261010):
~4.4 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Initial/final extractor snapshots retained. Originals retained until
analysis/CSV push; compressed evidence retained thereafter. Canonical
inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/native-abi/paired-byte-bound/run.py --out results/proto-paired-byte-bound-NEW
python3 experiments/proto/archive/native-abi/paired-byte-bound/extract.py --out results/proto-paired-byte-bound-NEW --csv experiments/proto/archive/native-abi/paired-byte-bound/results.csv
```

**Next:** Does grouping four recurrence steps instead of two reduce proof
work enough to offset the extra remainder handling and code size?
