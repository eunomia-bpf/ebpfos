# Assignment markers can describe complete stack storage

The [pointer-join record and CSVs](../history/data/v-pointer-joins-20261009.tar.gz.md) retain a failed initial local-slot control and a successful final native/BPF KVM comparison. Saved `recipes.json` identifies missing assignment-marker recognition in the initial compiler; that guest rejects nullable memory and executes no BPF cases. The final control admits and matches its native arm. These are original bounded results, with no current Linux admission or new execution attributed to this review.

## What was learned

Assignment tracking can describe an allocation through `dbg.assign` rather than a debug declaration. Looking only for declarations can miss source layout even though executable storage exists. The [historical repair](https://github.com/eunomia-bpf/ebpfos/commit/eb7b7e942) supplies the actual implementation: `localPointerRepresentationStorage` reads declaration intrinsics/records and assignment intrinsics/records tied to the allocation. The same saved header was inspected before another lane retired the archive; this lesson refers to its durable Git source, not to currently available raw.

An assignment marker must name that exact allocation, with empty address and variable expressions. A fragment or an adjusted field address does not describe the complete object. The saved implementation also requires a fixed single stack allocation, exact whole-object type size, an in-bounds complete pointer slot and an agreeing mutable, unannotated source layout. The final host controls retain partial, outside, dynamic, untyped, owned, RCU, const and atomic exclusions; these are compiler diagnostics.

## Scope and trade-offs

Reading both metadata forms preserves source-layout evidence at additional compiler-analysis cost. Treating every assignment as a declaration would invent complete bounds for partial storage; ignoring assignments can leave a real source obligation unresolved. Neither form grants pointee type, ownership, lifetime or write authority. Copying address bits still leaves subsequent read graphs and stock verification required. The old type pass on the final control continues to reject nullable memory.

The compiler owns metadata interpretation; [AGENTS.md safety](../../AGENTS.md#safety-invariant) and [typed memory obligations](../idioms/memory-model.md) own authority and verifier constraints. No verifier budget/rule changes follow from this fact. Separate historical image/compiler identities remain in the record; boot/BusyBox and general concurrent equivalence are untested.
