# Diagnostic map root for a synthetic component entry

`pass.cpp` replaces one null pointer argument at `f_probe_entry`'s call to
`P_ROOT_TARGET` with a checked `bpf_map_lookup_elem` result. Set the zero-based
`P_ROOT_ARG_INDEX`; the pass fails if that argument is not a null pointer.
Compile `map.c` with `P_ROOT_BYTES` set to the accessible byte extent and
link it with the source closure before running `p-entry-root,verify`.
`experiments/p-planner/entry-root/build-current.sh` records one exact build;
`run-current-kvm.sh` replays it on the saved current kernel image.
`build-timer-current.sh` uses the same pass for a saved `hrtimer_active`
closure. With `P_ROOT_INTERNALIZE_TARGET=1`, it also aligns the target's
LLVM debug subprogram flag with its local ELF linkage so BTF marks the function
static. LLVM 18 leaves that debug flag global after changing IR linkage.
`local_btf_linkage.py` makes the metadata-only correction for a named private
function; it leaves an already-local debug subprogram alone and rejects a
global IR definition. Both resulting BPF text sections are identical.
`run-timer-current.sh` replays either object on the saved image.

The map value is initialized compat state. It does not establish Linux object
identity, aliasing, lifetime, synchronization, or equivalence to a native
caller's argument. The verifier bounds-checks its accesses; it does not
type-check its contents. Arena compat safety is isolation, not verification.
This diagnostic must not be used as a component takeover binding.
