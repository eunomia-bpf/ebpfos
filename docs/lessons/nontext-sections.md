# Non-text section sequences looked like executable instructions

Assembly blocks contain metadata sections as well as call-site instructions. Encoding all directives as if they were one executable sequence can omit or misclassify kernel semantics.

## What happened

The 2026-10-05 [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md), Keep non-text sections out of bound MC sequences, records 21 host controls at `results/q-kop-section-encoding-20261005/`. [Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) show `_raw_read_lock` and `get_fs_type` compiling without a section pass but failing codegen with an earlier version; that control gained no admissions.

The [2026-10-05 pass-order report](../history/toolchain-before-end-state/p-loop-native-entries/SECTION-ORDER.md) records a separate CFG defect: the old whole-template alternatives rule replaced three `callbr` edges with two without removing an extra PHI input when destinations coincided. Leaving feature selection and duplicate-edge repair to the earlier section interpreter fixed malformed IR. In the full 1,031-root frozen recipe, `fpu_flush_thread` moved from that lowering failure to a retained callee's RSP constraint; emitted counts stayed 13 and admission was unmeasured. Four hundred thousand native userspace comparisons supplied host semantic diagnostics. Raw: `results/p-section-order-20261005/`. This assigns one authoritative interpreter to the section semantics; deleting directives or suppressing the PHI failure is not equivalent.

## Root cause

Inference: an encoder’s acceptance was mistaken for correct classification of text versus metadata. Feature and exception meaning belonged to the section interpreter first.

## Options and trade-offs

Dropping sections cheaply enables codegen but loses alternatives, lock annotations or fixups. Refusing them is honest but leaves large clusters blocked. A generic configured section interpreter plus MC instruction lowering requires more effort and careful pass order, fits P1/P4 and preserves stock checking. Speed cannot be inferred from host controls.

## Decision and rule location

[Design Compilation](../design.md) interprets alternatives, exception tables, jump labels and bug tables from the source headers.

## Notice it early

Test push/pop section sequences, nested directives and metadata-only blocks. Check the feature-selected instruction stream before claiming binding.

## Related lessons

[explicit relocations](explicit-relocations.md), [exception table types](exception-table-types.md), [configured machine features](configured-machine-features.md).
