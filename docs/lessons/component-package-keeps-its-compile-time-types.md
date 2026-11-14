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
