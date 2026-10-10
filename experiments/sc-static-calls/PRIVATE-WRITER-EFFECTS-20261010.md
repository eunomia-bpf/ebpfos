# Private writing-helper effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exclude bounded scalar computations on nonescaping local objects from callback-storage writes, following private helper bodies | Pending WK; 324 false unknown writes removed in a scoped source query, target sets still open | Fifteen compiler boundary controls and existing static/indirect suites pass; KVM pending |

The C++ query materializes only `sha256_ni_transform`,
`sha256_transform_rorx` and their private computational helper from WK
`162136`'s prepared IR, read in place with canonical BTF. Of 604 stores,
320 scratch writes and four helper writes become data-only; 280 rows are
unchanged, including 276 unresolved writes. The three source bodies' emitted
text is identical before/after. This is effect classification, not compilation,
admission or a whole-image target-set measurement.

The rule checks the actual remaining object extent, all derived address uses,
all native views and stored scalar dependencies. Captures, unknown calls,
variable offsets, pointer/code transport, overruns, foreign pointer merges and
implicit argument copies are refused. It grants no generated-code pointer
or write authority. The first build failed on a C++ lambda return-type mismatch;
the corrected builds and diagnostics are retained. The final fifteen-case
controls ran separately after the suite's twelve-case version.
The CSV whitespace failure was repaired with LF record endings; all 624
parsed records are unchanged.

Completed WK `132432` still reports 2,904 own-body / 2,696 closure-complete,
with no SC-owned loss. [Saved priorities](PRIORITY.md): clock read
(1,491 core / 14,389 image roots) and APIC
read (1,485 / 14,368) remain the leading saved priorities; their prepared
bindings retain unknown writers/updates. WK acceptance and execution are
unmeasured; no immediate admission gain is predicted.

[CSV](private-writer-effects-20261010.csv). Raw:
`results/sc-lifted-source-20261010.tar.gz` (selected source queries,
before/after compiler sources, actual tools, compiler controls, failed build,
commands and extraction script). No canonical IR, BTF or image was copied.
