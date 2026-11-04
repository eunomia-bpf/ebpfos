# A linker-map address did not identify executable instructions

A linker map contains data objects as well as code. Feeding every named range into instruction decoding confuses storage contents with executable extents and can invalidate a caller analysis before it reaches the real machine-code question.

## What happened

On 2026-10-10 the linked-image assembly batch reached real direct jumps but
could not name their targets: the retained original ELF had no symbols for
`memcpy_orig`, `memset_orig` or `__switch_to`; its linker map retained their
exact entries and sizes. The generic repair accepts only catalog or source-IR
functions whose complete map extent fits an executable section, and resolves
only an exact, unambiguous entry. Original unchanged entry jumps also carry
their observed C prototypes to separately lifted bodies. All-120 MC output
changes from 11 to 19 definitions, with none lost. Eight scoped bodies compile,
but pointer prototypes or unresolved real callees stop all eight stock loads
before their own-body checks. Fifteen host methods include interior, data,
oversized and ambiguous-entry refusals; 1,024 separately executed native/BPF
KVM pairs match for the stripped tail-entry family. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cites `results/p-linked-entries-20261010.tar.gz`, `candidate.json`,
`scoped/summary.json` and `differential/summary.json`. No full-run gain is
attributed; WK owns the next complete measurement.

The 2026-10-10 ordinary C caller work in [133e258d](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) records this classification distinction in [the contemporaneous narrow-register lesson](https://github.com/eunomia-bpf/ebpfos/blob/133e258d/archive/lessons/narrow-asm-input-upper-register-bits.md). The native caller scan uses ELF symbol types and executable section flags before decoding. [Batch analysis and CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-c-abi-20261010.tar.gz` and its decoder/parser controls. They give no separate count of map-data misclassifications or measured admission gain from this filter. The independently retained LKGS failure is in an actual executable extent and remains a different limitation.

## Root cause

Map address/name/size rows do not carry the executable classification required by machine decoding. [The source diff](https://github.com/eunomia-bpf/ebpfos/commit/133e258d) tests executable sections and FUNC/NOTYPE symbols with nonzero extents. Inference: interpreting a data range as instructions can create spurious decode failures or apparent transfers; no particular spurious transfer is claimed observed here. Linked data still matters to address-escape discovery, through its data scan.

## Options and trade-offs

Decoding every map row is simple and semantically unjustified. Filtering only FUNC symbols may omit real assembly code using NOTYPE labels. Combining actual executable section membership, eligible symbol kind and extent is modest compiler effort and preserves both C and assembly code discovery. Non-executable data is scanned for addresses rather than decoded. Unclassified or failed executable extents remain unknown instead of being assumed harmless. This adds no runtime work and changes neither Linux semantics nor stock-verifier rules; it fits [Design P2/P4 Compilation](../../docs/design.md). No performance improvement is measured.

## Decision and rule location

[NativeCallerRegisters](../../tools/componentizer/plan/asm_caller_registers.h) owns ELF classification for its native scan. [Design Compilation](../../docs/design.md) owns faithful machine interpretation. The map remains an input for names/ranges; it is not an independent proof that bytes are code.

## Notice it early

Inspect symbol type and actual section flags alongside map rows. Include allocated data and NOTYPE assembly entries in controls. Distinguish data classification from failures decoding valid executable bytes.

## Related lessons

[Incomplete native index](incomplete-native-caller-index.md), [native address escapes](native-caller-address-escapes.md), [ELF section identity](elf-section-name-versus-index.md), [assembly census parity](assembly-census-class-parity.md).
