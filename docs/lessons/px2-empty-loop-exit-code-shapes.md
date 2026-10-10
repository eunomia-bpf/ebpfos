# An empty length preserved the compact equality loop and its entry check

The [PX2 empty-loop prototype](../../experiments/proto/bpf-loop-empty-exit/README.md)
compared a constant-bounded 256-iteration loop with `if (i >= records) break`
against the same loop with `if (i == records) break`. Each captures
`records = data.records & 255`, so lengths range from zero through 255.
The index starts at zero and advances by one; the body cannot change the
captured length. These fixture facts make the two operations equivalent.
They do not establish a generic Linux predicate rewrite.

Ordinary Clang 18.1.3/LLVM 18 BPF v3 emits a zero-length check before the
first body in both forms. Both optimized forms lose the constant-bound
comparison; inequality keeps an incrementing index and a less-than loop
comparison, while equality becomes a BPF countdown with a nonzero backedge
test. The inequality ELF also contains a constant-valued setup branch.
Its eleven ELF conditional branches become ten JIT conditionals; equality
has ten at both stages. The actual saved output, rather than the source
predicate or optimized-IR branch count, establishes the machine shape.

Each form combines with tree/unhinted target-0 guard/probability-0.890625
hinted guard dispatch and inline/shared eight-step bodies with volatile
stores. Body IR compiles once per style. One one-vCPU KVM guest boots
unchanged canonical Linux 7.1.8 #10. All 12 stock loads admit and
12,288 BPF plus 2,048 separately run native C checks match 1,024 independent
single-step oracle cases. Every length 0–255 is checked for counts 0/112
and dominant targets 0/7. The 48 BPF and eight native empty cases retain
zero sum, all-ones observed and unchanged inputs/length. Final snapshots do
not prove every store, fault, concurrent observation or arbitrary kernel
behavior. No timing is measured and no budget changes.

Every equality pair saves six loaded BPF slots and 28 JIT bytes. The
unlinked entry differs by seven ELF slots (54→47), while public loaded
information reports 53→47 entry slots. Complete inline programs change
645→639 slots and 3,816→3,788 JIT bytes; shared programs change 489→483 and
2,779→2,751. JIT entries shrink 272→244 bytes, each preserving the same
number of machine registers: pushes/pops/leave 5/4/1. All 29 LLVM-reported
BPF stack frames remain zero bytes. Native guard/inline entries are both
246 bytes with eight calls and ten conditional branches.

| Style / dispatch | Processed `>=`→`==` | Total states `>=`→`==` | Peak states `>=`→`==` |
|---|---:|---:|---:|
| Inline / tree or guard | 39,656→39,638 | 2,411→2,410 | 238→238 |
| Inline / hint | 32,158→32,128 | 2,237→2,234 | 237→240 |
| Shared / tree or guard | 36,995→36,977 | 2,415→2,414 | 238→238 |
| Shared / hint | 29,497→29,467 | 2,241→2,237 | 241→243 |

Equality processes 18 fewer instructions unhinted and 30 fewer hinted.
Maximum states per instruction remain 37; hinted equality retains fewer
total states but two/three more peak states. None reaches the unchanged
1,000,000 processed-instruction limit. These counters do not measure
verifier wall time, memory consumption or execution cost.

The compact equality form survives an empty length by guarding its first
body. The inequality form also loses its constant bound here, unlike the
[preceding 1–256-length prototype](px2-loop-equality-removes-constant-bound.md).
The range changed at both ends and its arithmetic changed too; the results
do not isolate zero as the cause of cross-run code/proof differences. Exact
loop source and scalar ranges matter, and source, ELF, loaded bytecode and
JIT counts are distinct measurements. There is no product lowering rule or
WK admission gain from this toy control.

The prototype analysis cites raw `results/proto-bpf-loop-empty-exit-20261010/`,
retaining compressed compiler output/IR, KVM output, verifier logs and
public bytecode/JIT dumps. Its adjacent 16 CSVs total 510,106 bytes and
retain every verdict, comparison, bounded match and input order. Sources
match executed snapshots. [AGENTS.md](../../AGENTS.md) and
[design P3/P4/P6](../design.md) own the current requirements.
