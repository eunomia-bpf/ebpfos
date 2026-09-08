# Per-CPU compiled cache state

The old v32 frozen image had valid metadata only for CPU0. For39 caches, all117
CPU1–3 effective sheaves addresses landed in the free-page arena and had NULL
main pointers. The source alloc_from_pcs uses this_cpu_off before accessing this
state. old-state.json retains the actual old addresses and observations.

Runtime generation now reserves nonoverlapping metadata bands at those same CPU
deltas. Each CPU has private sheaves/main metadata and a disjoint quarter of the
existing cache objects. The kmem_cache descriptor is shared. Total object count,
pool page count and constructor coverage are unchanged. The regular-main union
is left zero; its capacity member belongs to the distinct prefilled-sheaf API.

Three tests and the existing runtime regression pass. A full new runtime was
generated from the retained compatible v32 image/portals/verifier/executor;
these are frozen artifact inputs, not a new verifier implementation or execution
route. Actual output bytes were read using compiled DWARF member offsets:
156 instances have valid private main pointers, and all8,480 objects occur
exactly once. The24,585,024-byte image fits the original25,165,824-byte reservation.
actual-summary.json records its exact binary identity; compiler-layout.json and
actual-instances.json retain the checks' source layout and addresses.

This is generated-state validation, not kernel execution or a lifetime proof.
The known KVM scalar-cache rejection remains unresolved. No BusyBox success is
claimed, and the legacy frozen inputs are preserved.
