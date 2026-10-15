# Native value ABI bulk

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---|---|
| Existing record/packet exporters plus fixed integer-array records | 4 interfaces / 5 BusyBox callers; leading 244 overlapping paths | WK pending; 3 newly compile 0→3,0 losses | One generic ABI family: 8,192 KVM result/store pairs, 0 differences; 44 host controls |

[Caller pairs](native-abi-bulk-20261015-callers.csv), [interfaces](native-abi-bulk-20261015-interfaces.csv),
[refusals](native-abi-bulk-20261015-refusals.csv), [controls](native-abi-bulk-20261015-controls.csv),
[registrations](native-abi-bulk-20261015-registrations.csv), [prototypes](native-abi-bulk-20261015-prototypes.csv),
[payloads](native-abi-bulk-20261015-payloads.csv), [counts/identities](native-abi-bulk-20261015-counts.csv).
Fixed, complete integer arrays may occupy an integer register; pointer, boolean, vector, annotated,
partial and dynamic arrays refuse. Source-register mapping and argument contracts
remain required. `do_brk_flags` lacks a complete mapping and stays refused.

KVM registers 5,639 IDs, all groups return 0. All 5,635 prior complete FUNC graphs and
26,122 original allocated payloads are preserved (seven sections append bytes).
`get_page_from_freelist`, `ksys_read`, `ksys_write` newly compile. SC keeps the exposed
`handle_mm_fault`/`shmem_symlink` native function-address stops; V keeps pointer contracts.
No controlled target-entry differential or BPF execution, per-entry differential, verifier or KOperation change.

WK image: `.build/p-native-binding-bulk-20261014/abi-bulk/image` (`5b663475275d`);
[compiler definition](native-abi-bulk-20261015.def), [capture list](native-abi-bulk-20261015-capture.def).
Same selected prepared source and frozen caller compiler/support in both arms.
Compressed raw: `results/p-native-abi-bulk-20261015/`, including initial fixture
refusals and unchanged final outputs after tightening annotation handling.
