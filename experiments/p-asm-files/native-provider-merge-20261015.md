# Compose native ABI exports before final optimization

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Merge generated exports into their original owning LLVM units | Not measured; **7 exports recovered**, 483 original bodies/443 initializers preserved, LLVM losses0 | One KVM native/native family: **32,768 cases, zero differences**; 22 refusal controls |

The C++ mechanism imports selected export definitions and reuses the original
callee LLVM values. It checks complete physical types, calling convention,
attributes, linkage, source definition/owning unit and the complete source
type graph (names, fields, offsets, qualifiers, annotations, arrays and enums). Original code, data,
inline assembly and initcalls stay in the owning unit. Runtime data/alias imports without identity, declaration-only callees and
inline assembly remain in their original owning units. Four original PoC functions keep
identical native machine bytes; the family covers six physical arguments,
packed input, a two-register result, recursive pointer records and one shared
state allocation.

This repairs pre-LTO provider composition needed to combine the complete
5,808-entry image with SC's checked dispatch. The earlier original-archive
catalog omitted164 generated providers. Seven retained ABI entries have now
been replayed; the complete combined image is **not ready**. No new wrapper,
registration, verifier change, scheduler execution or admission is claimed.
Matching-ABI direct-call behavior is unchanged; no new boundary-only timing
was measured. WK alone measures scheduler admission.

Four negative controls reproduced source-type misaccepts in the initial tool;
all four now refuse, and all seven real exports retain identical derived IR.
No combined kernel image used those mismatched control imports.
[Source-type comparison](native-provider-merge-20261015-source-types.csv).

The final four-CPU/1-GiB KVM guest uses the existing `c431e6a202d5` image and
executes a static userspace native ABI family, not scheduler bodies or BPF.
All three completed family attempts and the initial host assertion/control-input
errors remain in compressed raw evidence. Host checks alone are diagnostics.

[Units](native-provider-merge-20261015-units.csv),
[controls](native-provider-merge-20261015-controls.csv),
[machine code](native-provider-merge-20261015-machine.csv),
[KVM cases](native-provider-merge-20261015-family.csv),
[counts](native-provider-merge-20261015-counts.csv).
Raw: `results/p-native-provider-merge-20261015/`, including exact tools,
commands, selected derived units, family inputs and compressed guest logs.
Canonical IR/BTF/images borrowed in place; no whole-image/module batch.
