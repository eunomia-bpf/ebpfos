# One more count bit restores the thirty-two-step loop

**Question:** Does permitting counts 0–127 restore the thirty-two-step
loop removed at 0–63, and what changes in stock proof work?

**Setup:** Eight programs: narrow/wide count × ascending/reversed caller
masks × static/global linkage. Narrow masks are
`[1,3,7,15,23,31,47,63]`; wide masks add bit 64 to every entry, giving
`[65,67,71,79,87,95,111,127]`. The callee uses `n & 63` or `n & 127`.
Both source loops group thirty-two unsigned
`x = x * 1664525 + 1013904223` steps, with 16/8/4/2/1 remainder handling,
a 32-bit countdown, two 64-bit scalar arguments and one shared call.
Main group counts are 0–1 or 0–3. Noinline; source unrolling disabled.
Masks define toy semantics, not Linux limits; every defined step remains.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10 in
one-vCPU/4-GiB KVM. A C++ loader attaches to raw `sys_enter`, invokes
getpid and compares against a native single-step recurrence using each
variant's defined count. Both variants receive identical raw inputs:
0–127 and large complementary counts/selectors, with four seeds.

**Result:** All eight loaded and matched **65,536 native cases** (8,192
each), with input fields unchanged. Every program covers all thirty-two
remainders. Each wide program has **4,096 counts above 63**, reaches 127,
and exercises group counts 0/1/2/3 on 3,584/512/3,584/512 comparisons.
Narrow programs reach 63 and exercise group counts 0/1 on 7,168/1,024.

| Linkage / caller masks | Processed instructions, narrow → wide | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 186 → 280 | 17/16 → 26/24 | 4 → 4 |
| Static / descending | 165 → 212 | 15/15 → 19/17 | 1 → 4 |
| Global / either | 124 → 141 | 10/10 → 13/13 | 0 → 1 |

Processed work rises **13.7–50.5%**. Callee slots grow **51→55**,
emitted/translated program **113→117**, JIT bytes **556→565**.
No stock limit reached (processed limit 1,000,000). All four named globals
verify independently; complete logs are 101/169 bytes for static/global.
Zero is the actual reported narrow-global maximum. `rc=0` establishes
success despite stale saved errno 22. Cycles and verification time unmeasured.

The narrow callee again has six selects, no PHIs/IR branches and no BPF
backward jump. The wide callee retains i64/i32/i64 PHIs, five selects,
two IR branches and one BPF backward jump. Its main countdown is
`(w1 >> 5) & 3`, decremented as i32, with five BPF instructions per
continuing iteration. LLVM folds thirty-two steps to the same multiply/add
constants in both cases. Restoring the loop grows the main prefix
10→14 slots; the five remainder branches remain.
Static/global callee and caller pairs match before relocation; narrow/wide
pairs differ. All loaded callee bytes match emitted.

**What it teaches:** A fixed group size does not define the generated loop
or its verification cost: allowing one more count bit restores iteration
and substantially increases proof work for this fixture.
[Lesson](../../../../../archive/lessons/px2-loop-thirtytwo.md#px2-loop-thirtytwo-wide).
This extends [the eliminated-loop control](../loop-thirtytwo/analysis.md).
The workload, caller masks and callee bound change together; this does not
isolate an individual pruning decision or rank sixteen/thirty-two groups
at the same wider bound. Native comparisons cover the pure recurrence,
not intermediate effects in Linux loops; no product rule or WK gain follows.

**Data/raw:** [results.csv](results.csv), eight rows/7,246 bytes, records
verdicts, proof counts, sizes, source bounds, IR/BPF loop form, byte
comparisons, remainder coverage, maximum counts and all group-count totals.
[results/proto-loop-thirtytwo-wide-20261010/](../../../../../results/proto-loop-thirtytwo-wide-20261010):
~5.2 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Build originals remain until analysis/CSV push; compressed evidence remains
thereafter. Canonical inputs read in place; no whole-image run.

Reproduce from the repository root with a fresh output path:

```sh
python3 experiments/proto/archive/loops/loop-thirtytwo-wide/run.py --out results/proto-loop-thirtytwo-wide-NEW
python3 experiments/proto/archive/loops/loop-thirtytwo-wide/extract.py --out results/proto-loop-thirtytwo-wide-NEW --csv experiments/proto/archive/loops/loop-thirtytwo-wide/results.csv
```

**Next:** At the same 0–127 bound, does sixteen-versus-thirty-two grouping
reduce proof work when both generated functions retain loops?
