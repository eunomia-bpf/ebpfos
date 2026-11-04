# Layout migration with retained field pointers

**Question.** The previous migrations moved objects. What happens to live
pointers into retained fields, removed fields and fields whose width changes?

**Setup.** Native C++ plus libbpf C API in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0; Clang 18 compiled BTF.
Reuse the two layouts and migration planner. Register 100,000 objects and
one alias to each `count` field. Migrate scalar values to shadow objects and
write through aliases without rebinding. Keep old storage allocated, so
stale updates are observable without freed-memory access. Then repeat with
BTF-offset-based alias translation. Preflight aliases to a removed field and
a widened field; also fail at the final alias before publishing any slots.

**Result.** Scalar-only migration left 100,000 aliases updating obsolete
storage. Scalar copying took 4.06 ms; planning 100,000 alias translations
took 1.77 ms. After rebinding, every update reached the new object and all
retained fields/defaults matched (zero bad objects). Removed-field and
changed-width aliases were rejected. A failed full preflight preserved all
published alias slots.

**What it teaches.** Field-value preservation is insufficient when object
addresses change. Alias enumeration, pointer translation, pointee type and
transactional publication are separate obligations. BTF supplies offsets;
the prototype explicitly supplies the complete registry and alias list.
Keeping a pointer to a widened field needs coordinated recompilation of its
users, not just a new address. This does not solve pointer discovery,
embedded objects, lock addresses or preservation of observable addresses.
No concurrent migration or eBPF verification is claimed.

**Raw.** `results/px1-interior-pointers-20261010a/`: compressed console/build
logs, commands and summary.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe archive/experiments/proto/archive/runtime/migration-interior-pointers --native --btf \
  --out results/px1-interior-pointers-new
```
