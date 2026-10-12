# Native calls before source inlining

Raw: `results/p-native-source-20261012/` (gzip throughout).
[Key CSV](native-source-20261012.csv): 137 rows, 14,374 bytes.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Preserve selected original calls at the start of source optimization | 0 claimed; 34 original callers gain 182 boundary sites | 73 host source/graph checks pass; KVM differential and WK counts pending |

The LLVM 18.1.3 plugin consumes the existing native list and changes only
inlining attributes. It creates no imports or prototypes. Original CPU and
spinlock translation units retain 185 additional sites in total; three are
inside a native boundary. The private control list selects 88 already-declared
functions and supplies no registration authority. Both unselected builds are
byte-identical with/without the plugin. Configured frontend LTO preserves the
same calls; standalone instruction graphs and repeated application agree.

Use `-fpass-plugin=.build/p-native-source-20261012/source-boundaries.so` only
for eBPF source preparation, with the shared `EBPFOS_NATIVE_SET`. Keep the
ordinary native image build unchanged. Apply the existing checked
`ebpfos-native-set` importer to each source module before merging: the scoped
link renames local IRQ helpers to `.2/.3`. A late attribute pass restores no
already-inlined calls. Current canonical IR still needs SC's frame recovery.
SC owns matching-image prototypes, context/return/span contracts and
registration; WK owns the full run. No guest or image was built. Context
warnings (43 CPU/32 spinlock) remain; they confer no authority. The initial
count included one unchanged caller; its failed check and correction remain.
