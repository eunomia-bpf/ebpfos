# Per-function direct-call cut (2026-10-04)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The splitter now has an opt-in `--cut-native-callees` mode. It leaves the
selected root as a definition and converts each direct callee with an exact
matching-image address and BTF `FUNC` name into a one-target typed import.
Lane I's dispatch pass lowers that import to a counted native call, or to a
compiled export only when a callable provider definition has actually been
supplied in the same IR. Callees lacking an exact BTF name remain in the
unit and are counted as fallbacks. In particular, an LTO suffix is not
silently stripped from a static name: the base name can denote a different
native address. The previous whole-closure mode remains the default.

The current canonical cohort is 1,031 BusyBox-executed functions from Linux
`f696333e3`, linked IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`
and four-vCPU image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Both rounds use the same pinned `b691a797` P/U/ABI revision, lowering table,
feature bits, entry shape and stock verifier. The cut uses the current
splitter (binary SHA-256 `ba98a501047efeac13d05089b9977dd18771461cdad0d04c7269c2b52efd5df2`)
and the committed lane I dispatch pass. Preflight unmapped-operation
stops fell from **737 to 94 selected roots**. That is a compiler projection,
not a verifier admission or an executed component.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/m2-canonical-f696-20261004/standard-b691/`, `results/u-closure-20261004/canonical-cut/`, `results/u-closure-20261004/fixture-effect/`, `results/u-closure-20261004/fixture-arbitrary-native/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#closure-cut).
