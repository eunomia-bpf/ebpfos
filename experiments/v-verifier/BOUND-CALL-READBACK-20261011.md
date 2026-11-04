# Bound call readback

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing complete memory-helper inlining | WK pending; `__register_sysctl_table` and `insert_header` still compile with WK `052645` lowering | Existing [8,192-pair separate native/eBPF control](MEMORY-CALL-ABI-20261011.md); no new KVM execution |
| Proposed explicit hidden-visibility binding test | Withheld: identical prepared bitcode, zero compilation gain | Not run |
| Existing unused-object argument repair | WK [49-root selected tail](../../archive/history/wk-runs/wk-early-losses-20261011T0716.md) confirms `bad_inode_rename2` admission and selected closure | Existing [8,192-pair control](UNUSED-OBJECT-ABI-20261011.md) |

WK's current compilation checkpoint has 77 argument-ABI failures. A scoped
readback of three actual sysctl definitions retains the original helper
interface and emits 38,824/33,264-byte caller objects. The proposed predicate
adds nothing: LLVM 18 already reports the hidden helper as DSO-local. Both
preparations have SHA256 `e7676f7b2a888e06e6499a0756d30a8b38527e5ea8ae8f99e01be27c64c59756`.
An earlier device-creation scope retains a variadic interface; fixed-address
binding alone cannot repair it. Both candidates are withheld; product code
is unchanged. A failed host size-count script is retained.

[Key data](BOUND-CALL-READBACK-20261011.csv) cites compressed raw
`results/v-global-address-arguments-20261011.tar.gz`: source snapshots,
scoped inputs, both compiler builds, binding readback and seven-stage caller
compilation. Canonical inputs stay referenced. WK's selected recovery changes
multiple artifacts and protocols; full-image counts and isolated rule credit
remain pending. Pointer-provenance remains held.
