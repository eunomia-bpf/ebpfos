# List and tree writer phases

**Question:** Can construction alone justify permanent non-null list/tree
fields for U's strict store rule, and can LLVM record names identify their writers?

**Setup:** A C++ read-only scan of all 20,965 canonical IR functions and original
initializers, using U's published BTF layout helpers. Two separate one-vCPU KVM
guests run native `list_sort`, `rb_insert_color` and `rb_erase` extracted unchanged
from that IR, with Linux inline list/hlist/link helpers and private objects.
The same 36 cases in each: three key orders, twelve sizes from zero to 127,
885 nodes per guest. The second also observes `prev` during sorting.
LLVM/Clang 18.1.3; canonical Linux 7.1.8 #10 image/BTF read in place.
No BPF compilation, verifier extension, admission claim or whole-image batch.

**Result:** Construction alone is insufficient. All 4,053 observed sort
comparisons see at least one NULL `next` after the list was linked; 3,513 also
see NULL `prev`, in all thirty nontrivial cases. Sorted
lists regain circular links. All 885 deleted nodes have nonzero poison in both
list fields; no poison is dereferenced. Linked hlists have a NULL tail; the
tree's 885 linked nodes have 918 NULL child slots and 33 masked NULL parents.
Topology/stable-order checks report zero failures. [Native observations](native.csv).

The scan retains 2,238 BTF-identified write/field events in 569 functions and
7,186 initializer slots in 870 globals, classified by source scope as
initializers, construction style, link, unlink, poison, tree update, sorting
or unresolved class. [Writer counts](writers.csv), [field obligations](fields.csv).
It also retains 2,294 LLVM-only layout candidates, **excluded from field facts**:
canonical `hlist_add_head` uses a GEP spelled `list_head` to write `hlist_node.pprev`.
Opaque/partial/bulk/unresolved writes remain [coverage gaps](coverage.csv).
No whole-image non-null fact is established for any of the seven pointer fields;
`__rb_parent_color` is an integer. This is not a complete all-writer proof.

**What it teaches:** A circular-list contract needs checked construction,
exclusive mutation and inactive-node obligations. Hlist tails/empty heads and
tree leaves/root parents remain legitimately NULL after construction. Poison
is nonzero without being a live pointee. A checked annotation cannot erase
these source states. LLVM layout names cannot grant field identity or authority.
U owns the model and annotation decision; this prototype changes neither.

**Analysis/raw:** [analysis.md](analysis.md) analyzes
`results/proto-list-tree-writer-phases-20261010/`. Eleven adjacent CSVs are under
1 MB in total; full writer rows, host failures, native bodies, sources and KVM
serial output are compressed there. Scratch duplicates retire only after
analysis and extracts are pushed. Canonical assets are never copied.

```sh
python3 archive/experiments/proto/archive/typed-memory/list-tree-writer-phases/run.py --out results/proto-list-tree-writer-phases-NEW
python3 archive/experiments/proto/archive/typed-memory/list-tree-writer-phases/extract.py --out results/proto-list-tree-writer-phases-NEW
```

The seven copied Linux headers remain unchanged. Compatibility includes only
support sequential private objects in userspace; this measures no concurrency,
RCU, lifetime proof, kernel admission or eBPF execution.
