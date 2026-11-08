# Original key-erasure closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Three compiled / three stock-admitted / three running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.
An independent scalar ChaCha20 reviewer checks all **40,960 output words**.

`crng_fast_key_erasure` calls the original compiled `chacha_block_generic` →
`chacha_permute`. M2 lists this as a one-body field/global-write deficit:
the two ChaCha bodies repeat prior proofs, but their admission is now measured
in this complete caller closure. All three source bodies have actual loaded
FUNC BTF records. No external source implementation remains.

The configured LTO body has three formals: the key is already specialized to
`base_crng`. Its original debug prototype has four parameters, and saved BTF
omits this function's FUNC record. The old saved C++ producer refuses this
same extracted/expanded source with `write has no exact argument/extent
contract`; no old BPF object or old load result exists for this closure.

The C++ write analysis now follows direct, expression-free `dbg.value`
origins in the function's own scope. Every surviving formal needs one
consistent original parameter index, in order, matching the debug subroutine
type. If BTF retains the original prototype, compare it; otherwise find
compatible complete struct/array layouts and integer widths/signedness in
saved source BTF. Distinct matching object layouts remain ambiguous.
Equivalent integer spellings describe the same byte storage, never a nominal
record or lifetime. Changed members/counts, conflicting/missing origins,
expressions, reordered parameters, variadics, nonvoid results and unsupported
union/bitfield/recursive descriptions stay unresolved. No source argument,
adapter, cast, runtime lookup, native binding or verifier pointer trust is added.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-key-erasure-closures-20261007.tar.gz](../../results/u-key-erasure-closures-20261007.tar.gz), `results/u-key-erasure-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#key-erasure-closures).
