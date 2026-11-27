# Third source version: export the ordinary map declaration

1941 failed before candidate BPF_PROG_LOAD because the map's BTF linkage was
static (-95 from libbpf). The retained LLVM definition is weak_odr. The shared
unit extractor's source-global copying rule maps a unique initializer to
weak_odr; an ordinary replaceable C weak definition is copied with external
linkage instead (`batch_units.cpp`, GlobalVariable materialization).

The shared map declaration now has standard C `weak` and default visibility
attributes. Its type, one-element ARRAY shape, pinning, state initialization,
cache behavior and all three entry definitions are unchanged. Recompile the
component through the same producer. Before another report, inspect every
emitted map's LLVM/ELF/BTF linkage: source intent alone is insufficient.
The three entries still require one actual pinned map ID during publication.

This is a changed C source version. The -95/preload failure remains recorded
for r2; it is not relabeled an instruction-level verifier rejection. The
ordinary report will use new objects and a fresh guest, the existing bpffs
setup and unchanged resource/verifier settings. No application timing has
been submitted and the one five-pair cohort remains unused.
