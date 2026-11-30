# Volatile writes remove the grouping proof-work benefit here

**Question:** If every step writes a volatile field, does grouping retain a
proof-work benefit without LLVM's arithmetic folding?

**Setup:** Eight programs: sixteen/thirty-two steps per group × ascending
caller masks `[65,67,71,79,87,95,111,127]` or reversed masks × static/global
linkage. Each step performs unsigned `x = x * 1664525 + 1013904223`, then
`data.observed = x`, a volatile 64-bit field at offset 32 in a 40-byte map
value. Count remains `n & 127`; main group counts are 0–7 or 0–3, with
8/4/2/1 or 16/8/4/2/1 remainder handling. Public arguments are 64-bit,
countdown 32-bit, with one shared call. Noinline; unrolling disabled.
Masks define toy semantics, not Linux limits. The zero-count case leaves
`observed` at its initial all-ones sentinel.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes getpid
and compares results and final field values against a native single-step
fixture that makes the same volatile writes. Identical raw inputs cover
0–127 and large complementary counts/selectors, with four seeds.

**Result:** All eight loaded and matched **65,536 native comparisons**
(8,192 each), including result, final `observed` and unchanged input fields.
Each case has 552 zero counts, 4,096 counts above 63 and reaches 127.
All thirty-two remainder values and every possible main group count are covered.

| Linkage / caller masks | Processed instructions, sixteen → thirty-two | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 1,108 → 1,237 | 28/26 → 25/24 | 4 → 4 |
| Static / descending | 899 → 962 | 21/20 → 19/17 | 4 → 4 |
| Global / either | 519 → 524 | 14/14 → 12/12 | 3 → 1 |

Processed work rises **1.0–11.6%**, despite lower total/peak states in every
pair. Callee slots grow **123→224**, emitted/translated program **185→286**,
JIT bytes **993→1,563** (57.4% more). No stock limit reached (processed
limit 1,000,000). All four named globals verify independently; complete
logs are 101–102/169 bytes for static/global. `rc=0` establishes success
despite stale saved errno 22. Cycles and verification time unmeasured.

LLVM retains **31→63 volatile stores**, and BPF retains the same numbers of
64-bit stores. Every multiply/add uses the original single-step constants;
group-wide folding disappears. Both i32 countdowns and backward jumps
remain. Continuing main iterations grow **51→99 BPF instructions**:
three instructions per step plus decrement, exit test and backward jump.
IR remainder selects become branches: zero selects and 10→12 branches.
Caller bytes match across grouping before relocation; static/global callee
and caller pairs match.

The public translated dump differs from emitted callee bytes at exactly
the five/six data-map load relocation sites; all other bytes match. The
first load in case 0 changes from source register 0/immediate 0 to source
register 2/immediate 3 in the dump. The stock dump reports map IDs rather
than preserving unrelocated ELF loads. Full byte equality is recorded as
false, with changed slots and relocation sites preserved in the CSV.
[Map-dump lesson](../../../../../archive/lessons/px2-map-load-dump.md).

**What it teaches:** The [pure scalar control](../loop-wide-grouping/analysis.md)
relied on group-wide arithmetic folding. Retaining intermediate volatile
writes greatly increases code size, and larger groups now increase processed
proof work in every measured pair. State counts alone miss that cost.
[Grouping lesson](../../../../../archive/lessons/px2-loop-wide-grouping.md#px2-loop-volatile-grouping).
Final values and emitted stores are distinct observations: this run does
not count dynamic store events or observe their complete sequence. It
establishes no generic transformation of Linux effects or WK admission gain.

**Data/raw:** [results.csv](results.csv), eight rows/13,781 bytes, records
verdicts, proof counts, sizes, IR/BPF stores and loop form, final-field
matches, map relocation/dump differences and count/group/remainder coverage.
[results/proto-loop-volatile-grouping-20261010/](../../../../../results/proto-loop-volatile-grouping-20261010):
~6.0 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Build originals remain until analysis/CSV push; compressed evidence remains
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce with a fresh output path from the repository root:

```sh
python3 experiments/proto/archive/loops/loop-volatile-grouping/run.py --out results/proto-loop-volatile-grouping-NEW
python3 experiments/proto/archive/loops/loop-volatile-grouping/extract.py --out results/proto-loop-volatile-grouping-NEW --csv experiments/proto/archive/loops/loop-volatile-grouping/results.csv
```

**Next:** Does outlining one volatile step into a shared noinline function
recover code size, and what verifier work and call structure does it add?
