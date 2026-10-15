# Native nullable-result ABI

| Rule/group | Size | Advanced / admitted / lost | Differential |
|---|---:|---|---|
| Reverse complete argument-or-NULL result decoders | 2 interfaces, 4 call instances, 3 BusyBox roots | 3 / WK pending / 0; compilation 0→3 | One generic ABI family: 8,192 KVM pairs, zero differences; 21 host controls |

[Callers](native-nullable-results-20261015-callers.csv), [instances](native-nullable-results-20261015-instances.csv), [controls](native-nullable-results-20261015-controls.csv), [counts/identities](native-nullable-results-20261015-counts.csv), [paired inputs](native-nullable-results-20261015-inputs.csv).
`mm_alloc`, `copy_mm` and `uprobe_mmap` compile at 20/79/317 instructions.
Both dependencies appear on 841 overlapping paths in WK's October13 worklist;
this is historical reach, not current admissions. Same selected prepared source,
native definition/image and frozen support in both arms. The importer checks the
actual native argument/result prototype before reversing the whole decoder;
scalar escapes, altered decoders, copied storage and unknown pointer contracts refuse.
NULL arguments never require guessing a selector. Nullable typing and all caller
obligations remain with the verifier. No new native entry, KOperation or verifier change.

Raw `results/p-native-nullable-results-20261015/` contains the actual KVM run,
compressed source/tools/selected caller outputs, 18-root first-stop census and
refused export attempts. An initial mixed live-source/frozen-header build fails;
the final pair uses one committed tree plus only this rule. The generic family
covers 3,072 alias cases and 2,048 NULL inputs; no BPF or controlled Linux-entry execution.
WK retired the borrowed prepared module after these checks; its listed hash is
the prior committed reference. The selected paired inputs remain archived with
independently measured hashes.
WK: compiler plus existing `abi-bulk/image` (SHA5b663475275d),
`native-abi-bulk-20261015.def`; WK owns admission and all larger batches.
