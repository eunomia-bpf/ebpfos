# A component package keeps the types of the build that compiled it

Composition run 850 loaded nothing: `linked_entries=0`, every phase
`loader_rc=0` (the rc captured the phase switch, not the loader), and
`left-all-0.loader.stderr` said

    libbpf: extern (var ksym) 'kmalloc_caches': incompatible types,
            expected [465] array , but kernel has [9024] array
    pipeline bug: load 3/object-0.o: Invalid argument (-22)

465 and 9024 are BTF type IDs, not counts. The counts are the `nr_elems`
of the two arrays: the object had **1**, the image has **3**
(`kmem_buckets[NR_KMALLOC_TYPES]`, 3 x 14 pointers = 336 bytes).

`NR_KMALLOC_TYPES` is 3 only because `CONFIG_MEMCG` and
`CONFIG_SLAB_OBJ_EXT` are set. Compiling the same `loop.c` with the same
recorded recipe **now** gives `@kmalloc_caches = external dso_local global
[3 x [14 x ptr]]`, and a package built into a fresh output directory has
`nr_elems=3`, so the compile and the config were never wrong.

The package was simply old. `pair.py` re-runs `versions.py` into
`folder/release`, the same directory each time, and the compile chain there
ends in two rules that carry no prerequisites:

    compiled/%/program.o: compiled/%/codegen.stamp ;
    compiled/%/result.json: ... ;

So once `result.json` exists, `make` has nothing to compare `source.bc`
against and never rebuilds the object. A recompiled frontend with the right
type therefore sits beside a packaged object with the old one, and the image
accepts the package's type as the component's contract.

What to check: after any change to the build's configuration or generated
headers, a component package must show the same `nr_elems` for every
extern it declares as the image's own BTF does. The fastest check is the
object's own BTF against `inputs/aot.vmlinux`, on the type the loader names.

November15's will verification attempt720 shows the numeric-operation variant
of this mismatch. Preparation refreshed the current compiled entries, but
retained load.bc metadata named bit64=71155 while the current Native identity
map began at71159. Pool binding failed before a verifier guest with status3,
not a verifier rejection. An identity map from the target to itself cannot
translate a retained module. Shared preparation now asks the existing LLVM
metadata reader for that module's symbolic operation names and resolves them
against the actual target ELF, then re-emits through the backend. Parallel
modules share target resolutions by operation name; each module keeps its own
old IDs. The target ELF and resolver tools are ordinary make dependencies.
The original failure and focused proof are recorded in the
[KOperation analysis](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md).

The follow-up722 exposes why resolving after import linking is too late:
root and provider modules assign71190 to frame_address0 and fault_movzx64rm16
respectively, and LLVM appends both binding tables. Each source module must
normalize against the target while its numeric namespace is still distinct.
The census root and both provider paths now use the same per-call payload
rebinding implementation as backend emission before linking. The existing
binding guest fixture combines two colliding source namespaces; the earlier
single-operation fixture did not cover that import boundary.

November 16's focused composition loads 1166–1173 expose the source-condition
variant. Passing an explicit baseline C file suppressed the proposal adapter's
original-source conditions, and the later KOperation relocation re-emitted
LLVM without those conditions again. A leading legacy variadic-model message
was followed by real body verification and a terminal nullable-pointer refusal.
The shared proposal path now retains original facts per unit before merging
private copies, and the version producer carries that same original scope
through relocation. Decoded KOperation memory uses also need their original
source-use coordinates. After those repairs the unchanged driver baseline and
its retained candidate both load normally on Native and the isolation image;
the process component advances to an independent stack-index refusal. The
full evidence and remaining limits are in the [attribution analysis](../../../experiments/perf/attribution/analysis.md).

November 24's agent-loop replay1503 repeats that source-scope loss in an
experiment adapter: source_proposal.prepare(original=True) retained limited
original field facts, but bind_koperations.prepare was called without its
existing original_entries parameter. Its final backend emission therefore
lost those same facts. The adapter now passes its retained original prepared
entries through that API; it does not apply the unmodified-source flag to a
replacement. Earlier normal and site refusals remain in
experiments/usecases/uc2-agent-self-change/will-agent-20261124/site-review-1503.
