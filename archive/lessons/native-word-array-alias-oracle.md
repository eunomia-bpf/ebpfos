# A matching native comparison can use an invalid source alias

A differential oracle can match the translated program while violating the C
source rules that give the native computation its meaning. The 2026-10-10
recovery of byte-region controls therefore retained matching results as
diagnostics, with their source limitation explicit.
[Recovery](https://github.com/eunomia-bpf/ebpfos/commit/22b2f98c),
[saved analysis](../history/data/p-byte-regions-20261009.tar.gz.md).

## What happened

The saved `alias-fixture-note.txt` in the [byte-region record](../history/data/p-byte-regions-20261009.tar.gz.md)
says earlier fixtures accessed a 64-bit object through an `unsigned` pointer
and classifies those native comparisons as diagnostics only. Its adjacent
schema CSV preserves the complete note. The two nested attempt CSVs retain
matching saved native/eBPF CASE payloads, commands and verifier results;
matching observations do not remove that source limitation.

The note reports a later fixture using separate `unsigned` and
`unsigned long` arrays. The recovered nested attempts do not establish that
later fixture's execution. This review reproduces no compiler behavior and
runs no guest.

## Root cause

Reading a 64-bit object through an `unsigned` pointer made the saved native
comparison source-invalid, as the retained fixture note states. Equality of
CASE bytes is an observation, rather than evidence that the oracle preserved
C semantics. The [schema extract](../history/data/p-byte-regions-20261009.tar.gz.schema.csv)
preserves the complete note and the analysis distinguishes the two attempts.

## Options and trade-offs

- Keep the original comparison as a control: no rerun effort and useful saved
  diagnostic observations, but no source-valid differential claim.
- Use separate correctly typed `unsigned` and `unsigned long` arrays: the
  note's chosen revision directly expresses narrow and full-word domains,
  at the cost of changing the fixture and requiring new execution evidence.
- Use byte storage with explicit value copies: a possible source-valid way to
  express shared bytes, but additional copying and compiler transformations
  must be understood before timing or code-shape comparisons. This is a design
  option, not a reported run. None of these repairs establishes stock admission
  or atomic concurrency by itself; the [design](../../docs/design.md) requires faithful
  source lowering and a native differential oracle, rather than matching an
  invalid source test. Timing costs were not measured by this recovery.

## Decision and rule location

Use source-valid typed storage in the native oracle and retain an invalid
earlier control separately when repairing it. Stock admission and matching
bytes cannot establish C source validity. The current control lives in
[narrow_bits_driver.c](../archive/experiments/p-inline-asm/narrow_bits_driver.c);
the [design's measurement section](../../docs/design.md) owns differential evidence.

## Notice it early

Review the native object's declared type and each access type before counting
matched cases. Keep corrected-source evidence separate from older attempt logs;
a note reporting a repair is not evidence that its revised fixture ran.
This follows the [recovery analysis](../history/data/p-byte-regions-20261009.tar.gz.md).

## Measured source-valid alias case (2026-10-12)

The [suspended parser experiment](../../experiments/proto/archive/loops/continuation-input-output-alias/analysis.md)
uses an array of live eight-byte word objects, initializes their word members,
and places text through the character representation of the entire array.
The native parser writes through the address of a real word member while
reading through a character pointer into that array. All 520 correct compiled
comparisons match separate native Linux, including 200 outputs overlapping
bytes actually read. Redirecting the callee to a separate valid output word
preserves all numeric returns and reads but loses 416 requested outputs and
full memory images. This supplies a measured source-valid alias control for
this specific sequential parser, not a proof for arbitrary C aliasing.

## Related lessons

- [Narrow assembly inputs retain upper register bits](narrow-asm-input-upper-register-bits.md).
- [Nested guest logs need a separate archive review](retained-archive-layout.md#nested-guest-log-archives).

The October 13 [returned-container control/CSV](../../experiments/v-verifier/CONTAINER-RETURNED-READERS-20261013.md)
repeats this mistake: a `struct rb_node *` slot was loaded through `word *`.
Its 2,048 matching pairs remain diagnostic only. The corrected control returns
`struct rb_node **`, loads the declared pointer type, then converts its value
to a word; 2,048 fresh separate-native pairs match, ten globals verify at 614,
and the corrected baseline caller rejects at 81 before execution. Both earlier
and corrected raw archives are retained; matching output did not validate the
initial alias. Review the storage/access types before crediting a native oracle.

The [October18 iterator control](../archive/experiments/u-imports/null-iterator-exits-20261018/analysis.md) repeats the source-type error in C++: casting a request field to an unrelated `object *` yields 1,024 native mismatches. Constructing an actual `object` fixes the oracle without relaxing compiler alias rules. The corrected source-guarded loop has 2,048 matching separate native/compiled KVM records. A different generated-terminal control verifies but cannot execute through test-run (EPERM); its admission does not supply failure-path execution evidence. All attempts remain in raw receipts.

The October31 [volatile-transfer PoC](../experiments/p-compiler/c5-volatile-memory/analysis.md)
retains matching cast-backed aggregate trials as diagnostics. Its corrected
fixture declares the source and destination aggregates as actual input fields,
initializes the complete allocation including padding, and repeats the native
versus trusted-JIT KVM comparison successfully. Only that corrected run supplies
the C aggregate execution result.
