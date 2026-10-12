# Private helper inputs and native callers

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain assembly callers and code-address exposure outside LLVM uses; resolve MC aliases and exact data operands | None claimed; WK acceptance pending | Three paired host controls expose unsafe two-target encoding and preserve both known targets after refusal; KVM differential pending |

Native assembly passes `unrelated_target` to `callback_invoke`, while the old
compiler encodes only `target_add`/`target_xor`. Module/inline callers and an
assembler alias now retain `parameter_flow`; ordinary register streams still
close. Existing KOperation markers identify compiled edges without clearing
memory effects. The eight assembly controls and compiler suites pass
against frozen LLVM 18.1.3 dependencies; failed drafts remain in the archive.

The paired eleven-body APIC query verifies all selected IR and retains the
same two targets per binding, still open for writes and unread source effects.
WK’s latest completed ranking blocks 12,631/12,630 compiled closures on APIC
read/write, overlapping sets. This repair supplies no APIC closure gain.
Canonical assets were read in place; no image batch or guest was launched.

[Key CSV](assembly-caller-effects-20261012.csv). Commands, frozen sources,
compiler failures, native disassembly and normalized report metadata:
`results/sc-assembly-callers-20261012T020615Z/`, retained as
`results/sc-assembly-callers-20261012T020615Z.tar.gz`.
