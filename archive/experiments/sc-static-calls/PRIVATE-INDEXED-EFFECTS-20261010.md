# Bounded private storage effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Follow variable addresses inside fixed private allocations, checking source ranges and complete access spans | Pending WK; 204 false unknown write effects removed | Thirteen indexed-storage and fifteen private-writer compiler controls and both existing suites pass; KVM pending |

The paired C++ query materializes only `sha256_ni_transform`,
`sha256_transform_rorx` and their private computational helper from WK
`162136`'s prepared IR, read in place with canonical BTF. Of 604 store rows,
204 become data-only, 400 remain unchanged and none lose a classification;
72 remain unresolved. The three source bodies are byte-identical before/after.
The first compiler-control run failed without naming its variant; corrected
controls retain that failure and use actual overrun and non-unit-loop inputs.

This is source-effect classification. [Saved priority](PRIORITY.md) remains
clock read (1,491 core / 14,389 image roots), then the leading callback fields;
APIC read (1,485 / 14,368) is the leading static binding. Both retain unknown
writers/updates. Latest completed WK `132432` has 2,904 own-body / 2,696
closure-complete and no SC-owned loss; this change has no admission attribution.

[CSV](private-indexed-effects-20261010.csv). Raw:
`results/sc-private-indexed-effects-20261010.tar.gz` (paired source queries,
actual tools, compiler controls, extraction and commands). No whole-image
batch or KVM test was run; canonical IR/BTF/images were not copied.
