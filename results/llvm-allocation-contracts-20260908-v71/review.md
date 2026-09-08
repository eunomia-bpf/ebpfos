# Source allocation contracts

Removed blanket allocsize loss during source ABI lowering. Unchanged direct
functions/calls retain source attributes; rewritten pointer-frame edges get
separate attribute groups with invalid integer indexes removed.

LLVM provenance now reads allocsize and return noalias from the actual function
or call instead of an allocator symbol allowlist. Conflicting contracts,
product sizes, missing attributes and mismatched argument types are rejected.
Python validators authenticate the resulting sidecar and retain strict support
for previously recorded legacy contracts.

Validation: 69 provenance tests, eight source-closure tests, and the existing
source-to-BPF backend test pass. The actual retained mm/slub.c IR was reprocessed
through portable_ir: all 25 allocsize occurrences remain and opt-18 verification
passes. Raw source and output hashes are recorded in source-identities.txt.
Independent review found a non-size argument type gap; it was repaired and a
negative regression added before the recorded final suite.

These are compiler contract results, not KVM or BusyBox delivery. No allocation
lifetime, cache identity, publication authority or reclamation is inferred.
Cache creation can merge objects and task-cache extent is dynamic. The existing
current-task/credential scalar-pointer admission failure remains open;
execution_ready=0. A fresh complete source closure is being built separately at
.build/selfhost-successor-llvm-closure-v71; its result is not claimed here.
