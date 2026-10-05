# Native global bindings

Repository rules: [AGENTS.md](../../../AGENTS.md). Architecture:
[design.md](../../../docs/design.md).

`ebpfos-native-globals` binds initialized globals in native linker sections
which libbpf cannot relocate as BPF data maps. It runs before dispatch, ABI
packing, internalization and optimization. Given the actual image's unique
symbol inventory (`EBPFOS_NATIVE_ADDRESSES`), it replaces a definition with a
`.ksyms` declaration carrying the source debug type. The ordinary BTF extern
mechanism then binds it to the current native object. It does not copy shared
state or synthesize pointer permission. A missing symbol or debug type remains
unresolved and is logged. Constants with LLVM `global_unnamed_addr` can move
to `.rodata`: LLVM explicitly permits merging their address identities.

Build the plugin with the same LLVM installation as the componentizer:

```sh
clang++-18 -shared -fPIC -O2 $(llvm-config-18 --cxxflags) \
  tools/componentizer/native_globals_pass.cpp -o native-globals.so \
  $(llvm-config-18 --ldflags --system-libs --libs core passes)
python3 tools/componentizer/test_native_globals.py
```

The indirect driver accepts `--native-globals-plugin PATH` before its `--`
separator. This requires the default `pre-abi` placement. Whole-program
candidate discovery still runs before the per-function cut. Compiled,
component-export and counted native-call dispatch retain their existing ABI
and fault behavior.

The target image needs real BTF VAR records for these imports. Upstream pahole
v1.31's optional `global_var` feature supplies them, but the measured full-LTO
image initially failed stock BTF validation: optimized DWARF described discarded
objects, stale pre-LTO storage sizes and duplicate definitions from multiple
CUs. [pahole-native-vars.patch](pahole-native-vars.patch) applies to dwarves
v1.31 (`1f2805b6eef104df3125143c949b391f6122e5b9`). It emits a variable only
when its section, address and size match actual ELF `STT_OBJECT` storage, and
emits an identical DATASEC placement once. Top-level globals retain exact
name matching. With `global_var`, function-local static objects can use the
unique ELF name at their exact DWARF location and allocation size; neither
function prefixes nor numeric LTO suffixes are guessed. Ambiguous aliases and
optimized size mismatches remain omitted. Rejected metadata is diagnosed.
It does not change native instructions, BPF instructions, source types or the
kernel verifier. Upstream string-variable filters remain in effect.
Assembly-only globals without a defining debug type still
need a real type provider; they are not guessed by this pass.

`scripts/build-pahole-globals.sh` builds this upstream release with its pinned
libbpf submodule and the patch. `scripts/pahole-globals.sh` selects that build
and adds `global_var` to Kbuild's normal feature set. `PAHOLE_BINARY` can select
another compatible encoder. Canonical preparation/refresh and the native
typed-binding build use this wrapper by default. It adds real DWARF-derived
VARs at native image generation; it generates no BPF stubs or copied globals.
The default wrapper rebuilds the cached encoder when its applied patch differs
from the repository patch, so a metadata compiler update cannot silently leave
the previous binary active. The bootstrap records its applied patch only after
a successful build and can update that patch in place.
For a direct Kbuild invocation:

```sh
make -C SOURCE O=BUILD LLVM=1 PAHOLE=/absolute/path/to/scripts/pahole-globals.sh \
  -j2 bzImage
```

This compiler identity is **pahole v1.31 plus the linked patch**. The resulting
image is a metadata variant, not the original canonical image. Capture fresh
native addresses, feature bits and KOperation IDs from that image before
compiling objects. Numeric IDs from another BTF image are not interchangeable.
The cut census uses unchanged stock verifier semantics and limits.

The scoped-storage extension produces **9,446 VARs versus 8,815** on the frozen
260 image's debug ELF, with zero DATASEC overlaps and stock BTF_LOAD success in
four-vCPU KVM. Twelve of the 53 first missing-variable names from R's frozen
a306 round appear in this metadata. This is a coverage diagnostic across
snapshots, not twelve admissions or a composed gain. A new native image must
be built with this encoder and its actual BTF/operation IDs used before loading
or composing those imports. Metadata tests preserve ordinary globals and two
independent scoped statics while omitting an ambiguous alias and an optimized
eight-byte object whose ELF allocation is one byte:

```sh
python3 experiments/i-indirect/test_static_var_btf.py \
  --pahole .build/pahole-globals/build/pahole \
  --probe .build/i-native-btf/global-var-btf
```

Raw evidence: `results/i-static-var-btf-20261005.tar.gz`. Compiler, admitted,
substituted and clean-running deltas for this metadata-only validation are
all zero; the latest complete unified observation remains **758 / 17 / 17 / 14**.

Raw paired cohort arguments, build failures and KVM output are in
`results/i-native-globals-20261004/`. A host regression links the lowered
object against independently updated native state and checks 257 updates;
that is a compiler diagnostic. The two-object KVM fixture demonstrates stock
verifier admission of the typed import, not execution of a global read or
composed BusyBox coverage. Full measured results are recorded in
[the lane status](../../../experiments/i-indirect/STATUS.md).
