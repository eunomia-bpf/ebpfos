# A debug operand count does not establish a live value

The [scheduler pipeline check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-PIPELINE-20261015.md)
crashed in `CheckedPrototypeValues` at `getValue()->getType()`. LLVM 18 counts
an empty metadata location as one operand, while `getValue()` returns null.
The affected 159-function group contains 15 such locations in five functions.
The retained symbolized crash identifies the dereference; debugger setup also
records that gdb was unavailable.

Ignore killed locations and require a live value before considering a whole
pointer declaration. These locations carry no source type; inventing one or
removing the source instruction would be unsound. The combined group now
lowers 152 calls and 66 addresses and remains LLVM-valid. 322 host controls
include 136 empty-location mutations, retaining erased/conflicting-signature
refusals. This repairs compiler robustness, not kernel admission or execution.
Implementation: `tools/componentizer/indirect_calls/checked_value_prototypes.h`.

The [common native boundary replay/CSVs](../../experiments/p-asm-files/native-common-catalog-20261015.md)
repeats this assertion in export_scalar_packets.cpp on unchanged mm/vmalloc.c.
An operand count of one still permits a null killed value; dyn_cast_or_null
preserves the refusal when no live source formal exists. Eleven host controls
include a killed-only location and an irrelevant killed location; 8192 host
pairs match, and the separate KVM native/native family also matches8192 pairs.
No type or source-formal fact is inferred from the killed location.
Raw: results/p-native-common-catalog-20261015/.

## PP source discovery, 2026-10-17

The [factory-source discovery/CSVs](../archive/experiments/pp-process-versions/owner-analysis.md)
repeats this on the real native diagnostic owner: two killed locations have
empty metadata, and the first reader crashes at `getValue()->getType()`.
A GCC AddressSanitizer diagnostic locates the null read; gdb and Clang's ASAN
runtime were unavailable. Skip assignment intrinsics and require an ordinary,
whole, live pointer value before collecting a declaration. The final reader
handles the same complete source; skipped records establish no allocation or
owner fact. The crashing binary/source and symbolized diagnostic remain under
`results/pp-owner-discovery-20261016-{01,02}/`.
