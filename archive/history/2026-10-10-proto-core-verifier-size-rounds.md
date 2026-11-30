# proto-core-verifier-size — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="readme"></a>

## Original report: `experiments/proto/archive/native-abi/core-verifier-size/analysis.md`

<a id="readme-large-core-functions-and-block-boundaries"></a>
# Large core functions and block boundaries

Question: what stops large core functions before stock admission, and how much
state would splitting at every basic-block boundary move?

Setup: ten named functions from the canonical Linux IR, the saved LLVM 18.1.3
compiler in `.build/wk-whole-kernel/20261010T001808Z`, and the canonical stock
`2d3e88d9f` image in real KVM. Existing passes and verifier limits are unchanged.
Four emitted objects were offered to libbpf; entries were never executed.
`boundaries.cpp` measures SSA liveness on the prepared source, including PHI
inputs on their predecessor edges. This is a static cost estimate, not a split
implementation or a performance measurement.

| Function | BPF instructions | First obstacle | Blocks / edges | Largest edge: values / pointers / packed bytes |
|---|---:|---|---:|---:|
| `schedule` | — | typed CPU storage binding | 8 / 11 | 1 / 1 / 8 |
| `__schedule` | — | unresolved indirect calls | 74 / 120 | 14 / 12 / 101 |
| `__alloc_frozen_pages_noprof` | — | typed CPU storage binding | 21 / 32 | 10 / 6 / 64 |
| `__alloc_pages_slowpath` | — | typed CPU storage binding | 101 / 180 | 39 / 16 / 217 |
| `__alloc_pages_noprof` | 6 | libbpf cannot resolve real callee | 3 / 3 | 1 / 1 / 8 |
| `kmem_cache_alloc_noprof` | — | LLVM unimplemented opcode 22 | 3 / 3 | 3 / 2 / 20 |
| `vsnprintf` | 556 | libbpf cannot resolve `pointer` | 88 / 138 | 18 / 11 / 130 |
| `format_decode` | — | aggregate return ABI | 33 / 52 | 7 / 3 / 42 |
| `number` | 246 | libbpf cannot resolve `put_dec` | 55 / 87 | 16 / 3 / 73 |
| `__bitmap_equal` control | 67 | load entry reaches 8,193 pending jumps | 8 / 12 | 5 / 2 / 36 |

Only the last load reaches the verifier: 172,077 processed instructions of a
1,000,000 budget, maximum 4 states per instruction, 1,705 total and peak states.
The named root is **not independently checked** before the entry fails. Thus no
large core body reaches a measured verifier limit in this setup. Missing
statistics are unavailable measurements, not zeros or successful admission.

What it teaches: instruction size is not yet the first problem for these core
functions. A block split needs up to 39 live values, beyond the five BPF argument
registers; up to 16 are pointers whose provenance and bounds must survive.
For a simple store/load state representation, the static edge totals imply
9,534 value stores/loads across all slow-allocator edges and 3,670 across all
`vsnprintf` edges, plus transfer and dispatch instructions. These are sums over
the graph, not dynamic counts; actual cost depends on the executed path, spills,
alignment, and the representation of aggregates. The byte column excludes
objects reached through pointers. Returning to a dispatcher would add re-entry
overhead; nested BPF calls would encounter call-depth and combined-stack limits.
Separating global subprogram checks does not remove the load entry's own work.
No split is proposed as a verifier fix.

Raw: `results/proto-core-verifier-size-20261010-matched/` (`rows.json.gz`,
`boundaries.json.gz`, compressed compiler logs, `kvm/0.tar.gz` and serial).
The earlier `results/proto-core-verifier-size-20261010/` is an **invalid selection
attempt**, retained only to explain the inventory-numbering trap.

Reproduce after building `boundaries.cpp` against LLVM 18's `core irreader`:

```sh
python3 experiments/proto/archive/native-abi/core-verifier-size/run.py \
  --compiler .build/wk-whole-kernel/20261010T001808Z \
  --inventory results/wk-20261010T001808Z/functions.tsv.gz \
  --boundaries .build/proto-core-verifier-size/boundaries \
  --out results/proto-core-verifier-size-repeat
```
