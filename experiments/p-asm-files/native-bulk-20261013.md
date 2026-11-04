# Bulk native registration and caller failures

Raw: `results/p-native-bulk-20261013/` (compressed throughout).
[Entry CSV](native-bulk-20261013.csv), [failed-entry list](native-bulk-failures-20261013.csv),
[image CSV](native-bulk-image-20261013.csv), [297 failed callers](native-callers-20261013.csv)
and [cause ranking](native-caller-causes-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| One BTF-driven registration of the entire declared set | WK pending; 116 registered, 79 additional, 66 preparation failures | No per-entry study/test; one owned KVM boot confirms registration returns zero |
| Rank existing native callers from completed WK | 45/342 already admit; no new admission claimed | Report-only replay of 297 retained compilation records and 226 load triplets |

All 182 declarations are processed together by the C++ selector. It preserves
existing contracts, takes new prototypes from actual BTF and retains original
header bodies by address. No Linux body/prototype is rewritten. New entries
retain destructive-call permission; pointer results are conservatively nullable.
Failures are 17 missing unique FUNC prototypes, two physical argument limits,
and 47 missing void/buffer/string/flexible-extent contracts. A type alone cannot
supply those dynamic spans; the list records preparation failures, not kernel
registration refusals. No canonical IR/BTF/image was copied.

WK next-boundary image: `.build/p-native-bulk-20261013/image/arch/x86/boot/bzImage`,
BTF/ELF: `.build/p-native-bulk-20261013/image/vmlinux`; frozen set:
`.build/p-native-bulk-20261013/image/native-list/linux/ebpfos_native_set.def`.
The image links the active scalar-contract image's retained archive in place,
with its original configuration and verifier objects. One four-CPU/1-GiB guest
has an independent 240-second timeout, requests power-off and is reclaimed.
WK owns the next full run; this handoff does not replace its active image.

The retained object-opening diagnostics show 179 unresolved extern metadata
failures and 43 indirect-call failures. These are later-stage observations:
[WK's complete dependency-aware ranking](../../archive/history/wk-runs/wk-native-callers-20261013.md)
puts missing compiled dependencies first (179), followed by unresolved indirect
targets (44), small-return ABI (9) and byte-buffer authority (7). The extraction
repair fixes the observed metadata loss without discharging those dependencies.
The original diagnostic CSV remains unchanged. A first report-only decoder
passed strings instead of byte triplets; its failure remains retained.
