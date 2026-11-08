# Static kernel allocations in native BTF

Apply `pahole-static-storage.patch` to upstream dwarves/pahole v1.31
(`1f2805b6`). It extends the existing `global_var` feature to function-local
static storage and matches file statics by their actual ELF allocations too. Use this encoder through the normal image builder's `--pahole`
argument. Also apply `pahole-linkage-name.patch` when DWARF source names differ
from native symbol names. It reads standard DW_AT_linkage_name with the MIPS
fallback for functions and variables. Variable encoding retains the defining
linkage name across a separate specification; ordinary source names remain the
fallback when no linkage name exists. External linkage determines global
storage even inside a namespace. Suffixed functions keep separate
entries rather than sharing a source-name prefix; each retains its own prototype
and address checks. If objcopy has renamed a definition, a unique function
entry address in a linked image also supplies its actual ELF name. Section-relative
objects and ambiguous aliases cannot supply this fallback. Repeated descriptions of the same exact symbol still have
to agree. The change preserves symbol identities; it adds no pointer authority.
Apply `pahole-native-abi.patch` before the linkage-name patch when compiling the native x86 value ABI.
It maps expected entry registers from the source type layout, including hidden
result pointers, multiword records and whole-record stack placement. Logical
parameter numbers and BTF prototypes stay unchanged. Its complete layout also
supplies the later packed-stack location filter; unsupported layouts keep the
legacy fallback. `scripts/build-pahole-globals.sh` applies these maintained
patches in order and builds the standalone encoder. Keep `consistent_func`
enabled; incompatible entry registers and conflicting prototypes still refuse.
Ordinary `prepare_global_vars.cpp`, storage views, native contract
preparation and BTF ID resolution still run before loading the image.

The encoder selects a local ELF object by its native DWARF address, section
and exact extent. When the actual symbol is larger, its declared linker name
can retain the nominal C prefix; the complete symbol must still fit its
section and have no overlapping object, including aliases in the tail. The
existing storage normalizer then checks the whole allocation and completes a
supported flexible tail, or omits that description. The encoder does not
resize the C type or infer an unknown linker name from a larger extent. It publishes that object's actual ELF name, including any
function prefix or LTO suffix. It accepts only a single address location;
computed values, split storage, TLS, executable/nonallocated sections,
interior aliases, exact aliases and smaller or unidentified larger extents
receive no allocated VAR description from this encoder. These are typed-description limits, not
function or component refusals. The shared source importer still emits ordinary
relocations against original native symbols; missing symbols reach the linker.
For relocatable
ELF inputs, DWFL's relocated section base is subtracted before
comparing against the section-relative symbol value. Linked images retain
absolute addresses. The existing
native DWARF type and all its annotations supply the VAR value type. External
variable types, annotations and allocation checks stay unchanged; their BTF
names use the declared linkage names where available. Encoding a VAR establishes no pointer trust,
nullability, write authority or persistent lifetime; the source importer and
verifier continue checking those separately.

Use the repository-patched encoder for module BTF as well as the linked
kernel. A retained encoder with the same upstream version can contain different
storage matching code: the older canonical encoder omitted a real relocatable
module table, while the existing static-storage patch retained it. The focused
ELF test now keeps the allocation and alias checks for both DWARF address
encodings. The [module publication check](../../../experiments/v-linking/l9/module-storage/analysis.md)
uses the resulting VAR through the ordinary table mapping API and checks
restoration. No version-string or producer-identity gate is introduced.

Build and check in an owned temporary directory:

```sh
patch -d "$DWARVES_SOURCE_COPY" -p1 < tools/componentizer/native_set/pahole-static-storage.patch
cmake -S "$DWARVES_SOURCE_COPY" -B "$PAHOLE_BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF
cmake --build "$PAHOLE_BUILD" -j2
clang++-18 -std=c++17 -Ikernel/tools/lib -Ikernel/tools/include tools/componentizer/native_set/test_static_storage_vars.cpp -l:libbpf.so.1 -lelf -lz -o "$STATIC_VAR_READER"
python3 tools/componentizer/native_set/test_static_storage_encoding.py --before "$UPSTREAM_PAHOLE" --after "$PAHOLE_BUILD/pahole" --reader "$STATIC_VAR_READER" --out "$STATIC_VAR_TEST_OUTPUT"
```

The focused encoder PoC describes matching allocations and omits unsupported
typed descriptions. Further controls cover interior aliasing and a wrong
ELF symbol extent. It compares allocated machine bytes before and
after metadata encoding. Fixtures with intentionally invalid debug/symbol
metadata are never executed.

[Scheduler group measurement](../../../archive/experiments/u-imports/static-storage-20261015/analysis.md)
records the complete remaining source-storage group, exact image preparation
and KVM verdicts. V retains pointer-load and argument provenance work.

When relinking an already registered image, keep its existing type IDs and
contracts. Pass fresh native storage BTF from the patched encoder as
`--storage-btf FILE`, together with `--machine-object` and `--btf-source`, to
`relink_registered_image.py`. Its C++ `append_static_vars.cpp` adds every
eligible missing static allocation in one step. It checks the actual retained
ELF name, section, offset and complete extent, then requires an exact existing
type graph, including annotations. A unique complete named record fixes its
child identities through its existing edges; other roots require independently
unique nominal records, including records below pointers or arrays. Ambiguity,
overlap, changed layout, variable contracts and init/exit/per-CPU storage
do not gain typed allocation descriptions. Unresolved retained coordinates
are omitted while nominal type IDs are preserved; they do not stop source
compilation. Function prototypes and record graphs stay unchanged. Existing VARs
may receive the ordinary typedef/storage-view normalization; DATASEC coordinates
rebase to the actual ELF before selected cells are appended.
The ordinary storage views describe the appended non-record values.

Fresh `prepare_global_vars.cpp` and retained projection share the scalar
flexible-tail extent check in `flexible_storage_extent.h`. A complete zero-length
scalar array at the nominal record end can have a larger real allocation,
containing a whole number of elements. Its VAR keeps the C record type and
linkage while DATASEC keeps the exact ELF extent. Aliases, extern-only
descriptions and smaller or incompatible allocations receive no typed
allocation description; ordinary source-symbol binding still runs.
The upstream kernel `resolve_btfids` normalizer also preserves initialized
flexible tails before publishing native image BTF. It requires a final zero-bound
array of complete fixed-stride elements, including records containing pointers,
and a distinct matching ELF object. The nominal C type stays unchanged; the
VAR cell and DATASEC bounds describe the actual object and section. The compiler
separately checks source layouts and direct accesses against the real extent,
and withholds typed views for unproved offsets. Ordinary symbol binding still
runs, and the verifier decides the access. This changes no pointer or store contract. [Default preparation check](../../../archive/experiments/u-imports/fresh-flexible-storage-20261015/analysis.md).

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

For scalar objects defined in assembly, `relink_registered_image.py` also
accepts `--storage-source FILE.bc`. Supply original configured-header LLVM
declarations or the existing `__ebpfos_data_type_NAME` pointer captures made
with `__typeof__(NAME)`. The C++ completion step checks the complete scalar
type against existing native BTF and the strong ELF object's exact extent.
It permits an exact local linker alias to the same bytes, but withholds scalar
type completion for partial overlap, other exported identities, weak symbols,
pointer/aggregate roots, unknown contracts and nonpersistent/per-CPU storage.
These limits withhold a typed view; they do not stop ordinary symbol binding. Physical LLVM scalar
placeholders supply no C type. The compiler recovers their description from
the allocated native VAR before the ordinary layout checks, including the
existing scalar storage view. No capture object is linked into the kernel.
[Source scalar comparison and scoped results](../../../archive/experiments/u-imports/source-native-storage-20261016/analysis.md).

With typed globals enabled and no explicit storage source, the image builder
now collects complete extern declarations automatically from the configured
`kernel/ebpfos/native_set.c` headers through the ordinary source frontend.
This metadata-only compilation uses `-O0` so unused declarations survive;
its code and declaration witnesses are never linked. The existing scalar
type, contract, ELF identity and extent checks still decide which allocations
can receive descriptions. This creates no field read invariant or pointer
permission. [Automatic capture and scoped checks](../../../archive/experiments/u-imports/automatic-storage-20261019/analysis.md).
