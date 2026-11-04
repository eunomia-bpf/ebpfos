# Whole-word integer record prototypes

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Describe an existing integer register as a BTF scalar when its complete integer-only source record has the same width, retaining the logical record for linking. Share eligibility with scalar argument transport; allow unions, bitfields and padding without repacking. | WK delta pending; no new Linux admission claimed. One known candidate in WK's 109-row prototype cluster: `__ioapic_write_entry` changes its third parameter from STRUCT to INT, with identical executable sections. `ioperm_get` remains unchanged: its split source record lacks a usable whole-argument debug binding. | 4,096 separate native/eBPF KVM pairs, zero differences across six output words; 3,672 distinct returns. Three compiled exports independently verified, 66 instructions processed. The test driver initializes and observes state through those exports. |

[CSV extract](REGISTER-RECORDS-20261010.csv). Raw
`results/v-record-prototypes-20261010/`, archived as
`results/v-record-prototypes-20261010.tar.gz`. Only the two prototype candidates
ran through WK's ordinary compiler stages; no Linux load loop or full round.
The completed table remains `wk-20261010T035509Z`. Its scalar regression repair
is already pushed; its pointer losses are restored or stopped before their
bodies by verifier budgets. Those WK rechecks remain pending. Pointer-provenance
work stays held for U's decisive typed-pointer control; per-CPU is unchanged.

Host diagnostics: 1,073 paired results, unchanged executable sections,
repeat-pass BTF, unchanged native lowering, pointer/float/annotation exclusions,
valid padding and short bitfields. Extracted compatible units link with one
state definition; equal-width incompatible bitfield layouts reject. Existing
layout controls still reject ordinary overlaps, out-of-word fields, inconsistent
member widths and annotations. An aligned record carried by a narrower `i8`
argument remains excluded. The older single-member shortcut ignored field tags;
both classifier paths now exclude them ([lesson](../../archive/lessons/scalarized-integer-record-arguments.md)).

Raw retains failed controls: annotation exclusion, an older frozen extractor
without logical record preservation, duplicate unbound state, the revised
narrow-width expectation, and an omitted compiler environment on replay.
Final scoped objects have identical executable sections before/after. The
final compiler reproduces exactly the bitcode and object executed in KVM.
LLVM 18.1.3/BPF v3; verifier rules and limits unchanged. Native canonical Linux
and test-run-enabled Linux 7.1.8 #108 boot separately; identities are in the CSV.
