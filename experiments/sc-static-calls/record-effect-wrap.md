# SC: wrapped record addresses retain callback effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Require a preserved field offset before projecting a variable record address into callback fields or excluding its writes | Pending WK; correctness repair | Paired existing host compiler controls pass; KVM not run |

For a 24-byte record, index `(2^64 + 8) / 24` plus member offset eight
addresses byte **16**, another callback member. The old C++ analysis identifies
the unknown-index call as the member at byte eight. A second index,
`(2^65 + 16) / 24`, addresses byte **16** while naming the data prefix.
Excluding that write could omit a callback target.

The shared C++ proof now requires a power-of-two stride or a signed no-wrap
interval covering the complete access. Exact constant addresses retain their
actual member; unknown wide indices stay unresolved. Existing native views,
callback overlays and span checks remain required. Narrow signed indices and
bounded indices retain their fields; an `inbounds` marker alone supplies no
field projection. This proves field-position preservation, not allocation
extent. No source instructions change.

LLVM 18.1.3 built both frozen implementations. The old implementation fails
the added negative control; the repaired implementation passes the complete
existing object-type/effect controls and the product plugin check. No canonical
image batch or native/BPF execution was run. APIC and clock remain open;
WK's barrier table and closure count are pending.

Raw: `results/sc-record-effect-wrap-20261010/`, retained as
`results/sc-record-effect-wrap-20261010.tar.gz` (paired compiler controls,
commands, frozen sources, build logs and the initial failed control attempt).
[Key data](record-effect-wrap-20261010.csv).
