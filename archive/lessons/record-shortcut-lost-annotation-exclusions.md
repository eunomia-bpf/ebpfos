# A single-member record shortcut lost the annotation exclusions

A source record carried in one integer register has both a physical value
and a logical type. A shortcut for one-member wrappers accepted annotated
members that the recursive integer-record classifier refused, so the two
paths disagreed about which source contracts could be described as scalars.
The repair had to preserve the existing bits without silently discarding
annotation meaning. [Reported control](../../experiments/v-verifier/REGISTER-RECORDS-20261010.md).

## What happened

On 2026-10-10, [5e96765e](https://github.com/eunomia-bpf/ebpfos/commit/5e96765e)
shared whole-word record eligibility with scalar argument transport and added
annotation exclusions to the older wrapper path. The failed annotation
control remains in `results/v-record-prototypes-20261010.tar.gz`, alongside
later controls. The [analysis and CSV](../../experiments/v-verifier/REGISTER-RECORDS-20261010.md)
report 1,073 host pairs, repeat-pass BTF, compatible extracted-unit linking,
incompatible bitfield rejection and unchanged executable sections. Padding
and shorter integer bitfields are permitted; overlapping ordinary members,
out-of-word fields and inconsistent widths remain excluded.

Three generic exports admit with 66 processed instructions, and 4,096
separate native/eBPF KVM pairs match six output words with 3,672 distinct
returns. LLVM 18.1.3/BPF v3, canonical native Linux and test-run image #108
are identified in the extract. The real `__ioapic_write_entry` third parameter
changes from BTF STRUCT to INT with identical executable sections;
`ioperm_get` remains unchanged because its split record lacks a usable
whole-argument debug binding. Those two candidates were compiled, not
stock-loaded. No new Linux admission or WK gain is claimed.

## Root cause

The wrapper's alias, record and member checks omitted annotations that the
recursive path already excluded. Equal storage width and a simple member
shape did not establish that discarding the annotated source type preserved
its contract. The [C++ repair](https://github.com/eunomia-bpf/ebpfos/commit/5e96765e)
checks each of those levels; the complete-record path reuses
`scalarSourceWidth` rather than maintaining a second layout classifier.

## Options and trade-offs

- Reject all record arguments. This is cheap and conservative, but blocks
  already scalarized Linux calls without improving their physical values.
- Ignore annotations in the shortcut. This requires little code and can
  yield convenient BTF scalars, but loses a source-contract exclusion and
  does not justify stock pointer or effect authority.
- Keep shared eligibility and explicit exclusions in every entry path.
  This costs type-analysis and negative-control effort, preserves exact
  register bits and logical linking layouts, and leaves unsupported source
  contracts visible. This was chosen. No repacking or native lowering change
  was needed; runtime speed was not measured.

The chosen subset fits [Design P2/P3/P4 and Types](../../docs/design.md) with unchanged
stock rules. Pointer unions and guessed active alternatives remain outside
the scalar rule.

## Decision and rule location

[value_debug.h](../../tools/componentizer/component_link/value_debug.h) owns
the wrapper exclusions and physical description;
[scalar_source_bits.h](../../tools/componentizer/idioms/scalar_source_bits.h)
owns shared record eligibility. The [union/bitfield idiom](../history/idioms/unions-bitfields.md)
owns the source argument. [CONTRIBUTING.md](../../CONTRIBUTING.md) governs the actual
execution/admission scope. This change describes existing values, not new
write authority or a proven heap-lifetime rule.

## Notice it early

Run the same annotated alias, record and member through both shortcut and
recursive paths. Pair supported padding/bitfields with malformed offsets,
pointer/float alternatives and an equal-width incompatible logical record.
Compare executable sections independently from BTF and extracted linking;
one classifier's negative cannot stand in for every consumer's exclusion.

## Related lessons

- [Scalarized integer records](scalarized-integer-record-arguments.md).
- [Registration tags versus pointer contracts](registration-tags-versus-pointer-contracts.md).
- [BPF call ABI](bpf-call-abi.md).
- [Debug type recovery](debug-type-recovery.md).

The [October 12 root-union writer check/CSV](../../experiments/v-verifier/UNION-ROOT-20261012.md)
finds a different disagreement between root eligibility and recursive record
checks: the root accepts only structs while the storage-view proofs already
cover unions. Sharing those existing proofs restores four output qualifiers;
all 13 scoped bodies keep identical executable bytes. Root and nested tests
retain qualifier, ownership, pointer-use and bounds exclusions. WK admission
is pending; exact tools and failures remain in `results/v-union-root-20261012/raw.tar.gz`.

## Stored-address ABI recurrence, 2026-10-11

The [stored-address analysis/CSV](../../experiments/v-verifier/STORED-ADDRESS-ABI-20261011.md)
retains an initial 14-instruction rejection: the storage proof mistook the
compiler-generated destination `arg:nonnull` qualifier for source ownership,
leaving the saved input as unsized `void *`. The existing
`scalarArgumentSource(..., false, true)` option accepts that ABI qualifier
while retaining exact source layout, field annotations and slot bounds.
Dereferenced inputs, atomic stores, external slots and owned fields remain
excluded. This repairs representation transport through the existing numeric
ABI; it supplies no pointee or publication authority.
