# Non-text section sequences looked like executable instructions

Assembly blocks contain metadata sections as well as call-site instructions. Encoding all directives as if they were one executable sequence can omit or misclassify kernel semantics.

## What happened

The 2026-10-05 [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md), Keep non-text sections out of bound MC sequences, records 21 host controls at `results/q-kop-section-encoding-20261005/`. [Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) show `_raw_read_lock` and `get_fs_type` compiling without a section pass but failing codegen with an earlier version; that control gained no admissions.

The [2026-10-05 pass-order report](../history/toolchain-before-end-state/p-loop-native-entries/SECTION-ORDER.md) records a separate CFG defect: the old whole-template alternatives rule replaced three `callbr` edges with two without removing an extra PHI input when destinations coincided. Leaving feature selection and duplicate-edge repair to the earlier section interpreter fixed malformed IR. In the full 1,031-root frozen recipe, `fpu_flush_thread` moved from that lowering failure to a retained callee's RSP constraint; emitted counts stayed 13 and admission was unmeasured. Four hundred thousand native userspace comparisons supplied host semantic diagnostics. Raw: `results/p-section-order-20261005/`. This assigns one authoritative interpreter to the section semantics; deleting directives or suppressing the PHI failure is not equivalent.

The October 3 [c6daca5b metadata report](https://github.com/eunomia-bpf/ebpfos/blob/c6daca5b0198e80d34c66bbcb447c502ad145852/experiments/u-imports/SECTION-CONVENTIONS-METADATA.md) retained executable instructions while interpreting `.smp_locks` and `.discard.*` records before P's lifter. Original assembly metadata kept the earlier form lookup available. It changed 5,892 lock-record and 1,715 discard forms while retaining 6,253 forms containing a LOCK instruction, 1,693 alternatives and 926 exception-table forms. The paired 999-root KVM loads changed 257→258 objects/94→94 admissions; the sole extra object still rejected pointer typing. This bounded convention step did not implement every kernel patching behavior.

The later [exception-spanning alternative report](https://github.com/eunomia-bpf/ebpfos/blob/c7172f31fc4a88131433bb40e769e57c4a2655a0/experiments/u-imports/SECTION-CONVENTIONS-EXCEPTION-ALTERNATIVES.md) kept both outer labels and the original fixup entry around the selected instruction. It selected 231 FSRM-absent string-copy sites and left eleven unknown FSRS sites untouched until the fuller feature capture. The selected real `xfpregs_set` IR verified with its type-3 exception entry. The 259→260 object/94→94 admission aggregate gained an unrelated root; no affected direct root gained either result. Raw: `results/u-sections-20261003/{canonical,canonical-exalt}/`; [recovered stage outcomes and limits](../history/data/u-sections-20261003.tar.gz.md). Variant selection is not fault lowering. CONFIG_JUMP_LABEL and CONFIG_BUG were disabled in this image, so their absence supplied no coverage of those conventions.

## Root cause

The [2026-10-10 constant-section check](../../experiments/p-asm-files/BATCH.md)
adds another classification trap. In `results/p-linked-constants-20261010/`
(compressed alongside the cited CSV), the original image's `.rodata` has
ELF flags `0x33`, including WRITE. A linked RIP decoder candidate therefore
established no immutable table for seven BLAKE/SHA bodies and was withheld.
The section name alone is insufficient. Host controls also exposed three
old false acceptances: writing a materialized constant, reading NOBITS as
file contents and reading past the section end. The MC literal rule now
refuses these while permitting one-past address formation and shared sections.
Sixteen host methods pass; 1,024 native/BPF KVM pairs match for the supported
literal family. All 120 image results and overlay bytes stay unchanged.
Earlier fixture attempts stopped at private-frame pointer OR and unsupported
vector extraction, before any BPF execution; they establish no differential
result or original-body admission. The design's typed data/effect obligations
remain authoritative.

Inference: an encoder’s acceptance was mistaken for correct classification of text versus metadata. Feature and exception meaning belonged to the section interpreter first.

## Options and trade-offs

Dropping sections cheaply enables codegen but loses alternatives, lock annotations or fixups. Refusing them is honest but leaves large clusters blocked. A generic configured section interpreter plus MC instruction lowering requires more effort and careful pass order, fits P1/P4 and preserves stock checking. Speed cannot be inferred from host controls.

Keeping fault labels and their configured handler when selecting an alternative costs CFG/section analysis but preserves the remaining instruction and fixup obligations. Removing records merely to let the backend emit would discard Linux effects. Retaining original form metadata helped the historical rule lookup; restoring that lookup alone is not a current semantic proof. Today C++ section interpretation and MC lifting must preserve active source instructions, flags, ordering and fault behavior under unchanged stock checks. The load-only counts and focused native CFG controls establish no runtime-speed benefit, full patch-site handling or fault execution. [Metadata and exception-alternative reports](../history/data/u-sections-20261003.tar.gz.md), [Design Compilation and P4](../design.md).

## Decision and rule location

[Design Compilation](../design.md) interprets alternatives, exception tables, jump labels and bug tables from the source headers.

## Notice it early

Test push/pop section sequences, nested directives and metadata-only blocks. Check the feature-selected instruction stream before claiming binding.

## Related lessons

[explicit relocations](explicit-relocations.md), [exception table types](exception-table-types.md), [configured machine features](configured-machine-features.md).
