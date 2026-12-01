# Source debug types after LLVM record merging

**Question.** Can retained source debug types recover list/tree writer identity
when the canonical LLVM record spelling names an equal-layout record instead?
Which selected writers still lack that identity?

**Setup.** A read-only C++ LLVM 18/libbpf diagnostic selects 208 direct stores in
20 canonical functions from the published [writer census](../../../../../archive/experiments/proto/archive/typed-memory/list-tree-writer-phases/README.md).
The input includes 192 layout-only candidates and 16 BTF-identified controls.
The canonical linked module is decoded once in place; only these functions
are analyzed, and IR/BTF inputs are never copied. The analyzer follows constant GEP offsets to dominating `dbg.value`
operands in the store's active source inline frames. It compares source record
names, sizes, member names/offsets/widths and pointer depth with original BTF.
It preserves conflicting, unavailable and out-of-scope identities separately.
No source rewrite, BPF compilation, verifier load or whole-image batch occurs.

**Result and what it teaches.** Of 208 stores, 170 have target-field candidates,
one belongs to another record family and 37 remain unresolved. This includes
155 of the 192 layout-only candidates. The known `__vector_schedule_cleanup` store
recovers `hlist_node.pprev`, with a pointer-to-pointer member type, where LLVM
spells `list_head.prev`. Another selected candidate has source type
`hlist_bl_node`, outside the census's four records. Retained source types can
repair some layout ambiguities, but recovered field identity establishes
neither pointer validity nor write authority. The [analysis](analysis.md) and
adjacent CSVs give complete coverage and remaining gaps for this selected set.

**Raw path.** `results/proto-debug-list-tree-field-identity-20261010/` (untracked,
compressed), including stopped diagnostics and an attempt with no recovered
exit record, with their partial outputs. This is host compiler
evidence, not KVM execution or stock admission.
The recurring [field identity lesson](../../../../../archive/lessons/llvm-gep-layout-is-not-source-field-identity.md)
records the new coverage and limitations; workstream U owns the product decision.

Reproduce the final diagnostic without replaying the interrupted attempt:

```sh
python3 experiments/proto/archive/typed-memory/debug-list-tree-field-identity/run.py \
  --out results/proto-debug-list-tree-field-identity-REPEAT
python3 experiments/proto/archive/typed-memory/debug-list-tree-field-identity/extract.py \
  --raw results/proto-debug-list-tree-field-identity-REPEAT \
  --dest results/proto-debug-list-tree-field-identity-REPEAT/key-data
```

Each new run needs its own committed analysis and CSV extract before raw can
be deleted, as required by CONTRIBUTING.md. No product-path change is proposed here.
