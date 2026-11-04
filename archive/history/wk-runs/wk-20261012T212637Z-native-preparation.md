# Eleven native imports in the prepared whole-image graph

Raw: `results/wk-20261012T212637Z/`. [CSV extract](wk-20261012T212637Z-native-preparation.csv).

The sole whole-image controller finished assembly/call-binding preparation and
began per-function compilation using SC's eleven-entry frozen list from kernel
pin `120db2307`, image `fb4facfe88af`, descriptor ELF `49ef5c22c904`, matching
libbpf and the unchanged configuration and verifier limits. This checkpoint
reads the real compiler's completed `functions.tsv.gz`; it starts no second
compiler or KVM run. Compilation, verifier admission and closure remain pending.

The prepared graph contains 21,598 entries and retains all 20,965 original
function names. Eleven entries are declared native imports: nine replace
original bodies in this stage, and the two APIC trampoline entries are auxiliary
names. Native bodies are not compiled or counted as own-body eBPF admissions.
There are 393 distinct caller/callee import edges across 344 callers, including
342 original callers. Every recorded native edge names a prepared native entry
and occurs in that caller's real callee list. Only these compiler-marked edges
are removed from the eBPF dependency obligations; ordinary edges remain required.
The verifier must still check each emitted kfunc call against its prototype.

The canonical BusyBox trace contains 1,012 names. Twenty-one of them directly
call native imports through 22 distinct edges. This is a graph observation,
not 21 new admissions or a projected closure gain: remaining caller, callee and
prototype checks are unresolved. The completed baseline remains 53/1,012
BusyBox functions admitted with closure; replacement and boot are untested.

`native-set.gz` records 620 native call sites before subsequent preparation;
`bindings.gz` records 623 after binding lowering. These count IR call sites,
whereas the CSV's 393 edges deduplicate repeated calls by caller and callee.
`native-preparation-readback.py.gz` and its compressed JSON retain the readback
and consistency assertions. After this analysis and CSV are pushed, those
unused readback artifacts may retire; the active inventory and P9 inputs remain.
