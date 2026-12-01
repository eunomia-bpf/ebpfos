# Loop counter direction — retained report

Commands retain their original repository working-directory context.

## Original README

# Counting up versus counting down

**Question:** For the same bounded operation, does counting down rather than
up change stock verifier work or JIT size?

**Setup:** Eight programs: ascending masks `[1,3,7,15,23,31,47,63]` or
reversed masks × increasing/decreasing counter × static/global linkage.
Eight branches select mask, mixed seed and result addition, then make one
shared call with two 64-bit scalar arguments. The callee masks count with
63 and repeats unsigned `x = x * 1664525 + 1013904223`. Both counters are
64-bit; noinline, unrolling disabled. Counting up compares `i < count`;
counting down tests `remaining != 0` and decrements after each iteration.
Zero count runs neither body. The masks define the toy operation; they do
not cap Linux work.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; stock Linux 7.1.8 #10 in
one-vCPU KVM with 4 GiB. The C++ loader attaches to raw `sys_enter`, invokes
getpid and compares against a native increasing-counter recurrence.

**Result:** All eight loads passed, each matching 4,096 native cases:
**32,768 total**. Every object has 71 emitted/translated BPF slots and
372 JIT bytes. Both callees have nine slots. Optimized IR and BPF retain
one shared call and distinct loop forms; caller bytes match across
directions before relocation, and static/global pair callee bytes match.
Saved loaded callee bytes equal emitted callee bytes for all eight.

| Mask assignment | Linkage | Processed instructions, up / down | Total / peak states, up → down | Max states/instruction, up / down |
|---|---|---:|---:|---:|
| Ascending | Static | 679 / 509 | 23 / 20 → 24 / 20 | 4 / 5 |
| Ascending | Global | 381 / 442 | 11 / 11 → 14 / 14 | 3 / 4 |
| Descending | Static | 668 / 480 | 20 / 18 → 20 / 17 | 4 / 4 |
| Descending | Global | 381 / 442 | 11 / 11 → 14 / 14 | 3 / 4 |

The increasing loop initializes a separate counter and has one conditional
backedge. The countdown removes that initialization but emits a conditional
zero exit followed by an unconditional backedge: four versus five BPF
instructions per loop iteration, with equal total slots. Four globals
report independent `recurrence` success. No limit reached; processed limit
is 1,000,000. Complete level-one logs are 101/169 bytes for static/global.
Load return is zero; retained errno 22 does not indicate load failure.

Cases cover all branches, counts 0–63 plus large raw counts with matching
low bits, four seeds and large selectors. Input fields remain unchanged.
Cycles, load time and individual callee visit counts were not measured.

**What it teaches:** Countdown saves 170/188 processed instructions for
these statics but adds 61 for the globals, despite unchanged BPF/JIT size.
Loop direction has no universal proof-work benefit; the emitted control
flow and verification context matter. This is bounded execution evidence,
not a product lowering or WK admission gain;
[lesson](../lessons/px2-loop-counter-direction.md).

**Raw path:** [results/proto-loop-counter-direction-20261010/](../../results/proto-loop-counter-direction-20261010)
(~2.7 MiB, compressed): original/final sources, IR, objects, disassembly,
build commands, complete KVM serial/archive, verifier logs, translated BPF,
native comparisons, summary and audit. After guest completion, a Python
module-name collision stopped host postprocessing. The import was repaired
and the saved archive audited without another guest run; the preceding
width prototype's same import was repaired too;
[trap](../../docs/dev/lessons/px2-prototype-helper-import-shadowing.md).
Canonical image/library used in place; no whole-image compilation or load.

```sh
python3 experiments/proto/archive/loops/loop-counter-direction/run.py --out results/proto-loop-counter-direction-rerun
```

**Next question:** Can an ordinary branch-likelihood hint change the
countdown's emitted backedge and verifier work?
