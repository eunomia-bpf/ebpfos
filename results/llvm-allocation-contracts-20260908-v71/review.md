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
execution_ready=0. The fresh complete source closure passed all 539 translation units (502 BPF,
8 state-only, 6 zero-runtime, 23 KOperation; zero unlowered). KOperation closure
and whole graph passed with zero unresolved entries. The successor image,
portals and request passed: 1,466 components, 146,403 instructions and 7,085
compiler calls. Production kstrdup now carries llvm-allocsize-noalias-return-v1;
both Python validators accept that actual sidecar. Manifests and raw logs are
retained here. The rebuilt program differs from v70; no identical-byte or new
KVM result is claimed. __memcpy remains a generated assembly-semantic provider
in both versions, requiring admission; it is not a new host-library fallback.

Retained build chain: .build/selfhost-successor-{llvm-closure,koperation-closure,
component-graph,canonical-providers}-v71, then
.build/selfhost-successor-{load-image,portals}-compiler-kvm-v71 and
/tmp/opencode/v71-allocation-contracts. All output directories preserve prior
versions. The provenance binary is
.build/selfhost-successor-tools/ebpfos-pointer-provenance-v71.

Next implementation must connect the live cache allocation extent and identity
through pointer stores/copies/publication, reference protection, and matching
direct/RCU-delayed reclamation. Current production storage is ARRAY/AS0; the
separate AS1 arena execution diagnostic does not authorize a blind conversion.
No local-allocation-only extension or additional preflight closes this path.
