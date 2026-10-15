# Static kernel allocations in native BTF

Apply `pahole-static-storage.patch` to upstream dwarves/pahole v1.31
(`1f2805b6`). It extends the existing `global_var` feature to function-local
static storage. Use this encoder through the normal image builder's `--pahole`
argument; ordinary `prepare_global_vars.cpp`, storage views, native contract
preparation and BTF ID resolution still run before loading the image.

The encoder selects a local ELF object by its native DWARF address, section
and exact extent. It publishes that object's actual ELF name, including any
function prefix or LTO suffix. It accepts only a single address location;
computed values, split storage, TLS, executable/nonallocated sections,
interior aliases, exact aliases and incompatible extents refuse. The existing
native DWARF type and all its annotations supply the VAR value type. Existing
top-level emission is unchanged. Encoding a VAR establishes no pointer trust,
nullability, write authority or persistent lifetime; the source importer and
verifier continue checking those separately.

Build and check in an owned temporary directory:

```sh
patch -d "$DWARVES_SOURCE_COPY" -p1 < tools/componentizer/native_set/pahole-static-storage.patch
cmake -S "$DWARVES_SOURCE_COPY" -B "$PAHOLE_BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF
cmake --build "$PAHOLE_BUILD" -j2
clang++-18 -std=c++17 -Ikernel/tools/lib -Ikernel/tools/include tools/componentizer/native_set/test_static_storage_vars.cpp -l:libbpf.so.1 -lelf -lz -o "$STATIC_VAR_READER"
python3 tools/componentizer/native_set/test_static_storage_encoding.py --before "$UPSTREAM_PAHOLE" --after "$PAHOLE_BUILD/pahole" --reader "$STATIC_VAR_READER" --out "$STATIC_VAR_TEST_OUTPUT"
```

The ten-function PoC retains five newly described allocations and five
refusals. Two further allocation controls reject interior aliasing and a
wrong ELF symbol extent. It compares allocated machine bytes before and
after metadata encoding. Fixtures with intentionally invalid debug/symbol
metadata are never executed.

[Scheduler group measurement](../../../experiments/u-imports/static-storage-20261015/analysis.md)
records the complete remaining source-storage group, exact image preparation
and KVM verdicts. V retains pointer-load and argument provenance work.

When relinking an already registered image, keep its existing type IDs and
contracts. Pass fresh native storage BTF from the patched encoder as
`--storage-btf FILE`, together with `--machine-object` and `--btf-source`, to
`relink_registered_image.py`. Its C++ `append_static_vars.cpp` adds every
eligible missing static allocation in one step. It checks the actual retained
ELF name, section, offset and complete extent, then requires an exact existing
type graph, including annotations. Every record in that graph must have one
nominal identity, including records below pointers or arrays. Ambiguity,
overlap, changed layout, variable contracts and init/exit/per-CPU storage
refuse. Existing VARs, function prototypes and all existing non-DATASEC type
descriptions remain unchanged; DATASEC entries gain only the selected cells.
The ordinary storage views describe the appended non-record values.

The retained path needs LLVM18 development libraries to build the projector.
Without `--storage-btf`, retained storage-view refresh and fresh image
encoding keep their existing paths. The supplementary BTF must come from the
same native allocation layout; it is not a replacement for missing types or
unproved source identity. Host checks:

```sh
python3 -P tools/componentizer/native_set/test_append_static_vars.py \
  --projector "$RETAINED_IMAGE/native-resolver/prepare-global-vars" \
  --out "$STATIC_VAR_TEST_OUTPUT"
```
