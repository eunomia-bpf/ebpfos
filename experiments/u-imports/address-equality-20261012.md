# Original object addresses established by source equality

The non-null argument analysis now recognizes a source branch equating an
original pointer to a fixed member of a known object. Constant address offsets,
including `container_of` subtraction, are accepted only when the resulting
address lies inside that complete object. This extends the shared caller proof;
every generated contract still requires the actual verifier's pointer, bounds,
address-space and lifetime checks.
[C++ rule](../../tools/componentizer/idioms/image_nonnull_arguments.h),
[CSV](address-equality-20261012.csv).

Only a dominating equality edge supplies this fact. Opposite and non-dominating
edges, variable offsets, one-past/outside addresses, overflow, weak roots and
integer pointer reconstruction refuse. Source instructions and branch behavior
are unchanged. LLVM optimization attributes and dereferences supply no proof.
Neither a containing object nor a non-null address establishes a loaded field's
publication phase, pointee type or write authority.

Raw: `results/u-address-equality-20261012/` and the source-only priority queries
in `results/u-zone-nonnull-source-20261012/`, compressed commands and outputs.

**65 argument controls** pass, including eighteen new equality/offset cases;
input instructions remain exact and stale facts are recomputed. The fixture's
same SSA source produces no contract with the previous reader and one checked
non-null argument with this rule. A fresh four-CPU KVM run admits its global
reader at **56 processed instructions**; all **2,048 records** match the same C
source run separately on native Linux. Both equality arms execute; the inferred
argument is checked at its real global call. No source NULL check was inserted.
Candidate image `537ff7025036` and native image `b068d04e3e74` are reused in
place; the compressed identities retain full SHA-256 values.

A read-only analysis of the canonical linked source still reports **813**
candidates across **29,820** pointer formals in eleven rounds. No original
admission is claimed. Zone's sixty LLVM calls retain **27** source proofs,
**29** unproved offsets and **4** unproved forwarded formals, as well as its
open physical interface. The remaining offsets include a variable zone index;
proving the containing object alone cannot bound it. Ring argument zero retains
24 loaded producers, five unknown formals and two fixed source proofs; its
nullable descriptor field and construction/publication obligations remain open.
The priority source slices retain these original address operations.

[Containing WK `a50c7c3eedf0`](../../archive/history/wk-runs/wk-hubs-20261012T160501385187Z.md)
includes `d1595a861` and reports six-hub delta **0/0/0** on image
`5685a9928bbe`, with unchanged zone/ring nullable-pointer refusals. It measures
13 required units, twelve emitted and four admitted/closed callee bodies; those
four are not hub gains. It supplies containing non-regression feedback, without
isolated attribution or acceptance of the new kernel's untrusted/non-null
pair on that older image. The separate source fixture above uses the actual
new image. **Annotations added 0; U total 1.**
