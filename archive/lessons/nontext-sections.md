# Non-text section sequences looked like executable instructions

Assembly blocks contain metadata sections as well as call-site instructions. Encoding all directives as if they were one executable sequence can omit or misclassify kernel semantics.

## What happened

The 2026-10-05 [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md), Keep non-text sections out of bound MC sequences, records 21 host controls at `results/q-kop-section-encoding-20261005/`. [Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) show `_raw_read_lock` and `get_fs_type` compiling without a section pass but failing codegen with an earlier version; that control gained no admissions.

The [2026-10-05 pass-order report](../history/toolchain-before-end-state/p-loop-native-entries/SECTION-ORDER.md) records a separate CFG defect: the old whole-template alternatives rule replaced three `callbr` edges with two without removing an extra PHI input when destinations coincided. Leaving feature selection and duplicate-edge repair to the earlier section interpreter fixed malformed IR. In the full 1,031-root frozen recipe, `fpu_flush_thread` moved from that lowering failure to a retained callee's RSP constraint; emitted counts stayed 13 and admission was unmeasured. Four hundred thousand native userspace comparisons supplied host semantic diagnostics. Raw: `results/p-section-order-20261005/`. This assigns one authoritative interpreter to the section semantics; deleting directives or suppressing the PHI failure is not equivalent.

The October 3 [c6daca5b metadata report](https://github.com/eunomia-bpf/ebpfos/blob/c6daca5b0198e80d34c66bbcb447c502ad145852/archive/experiments/u-imports/SECTION-CONVENTIONS-METADATA.md) retained executable instructions while interpreting `.smp_locks` and `.discard.*` records before P's lifter. Original assembly metadata kept the earlier form lookup available. It changed 5,892 lock-record and 1,715 discard forms while retaining 6,253 forms containing a LOCK instruction, 1,693 alternatives and 926 exception-table forms. The paired 999-root KVM loads changed 257→258 objects/94→94 admissions; the sole extra object still rejected pointer typing. This bounded convention step did not implement every kernel patching behavior.

The later [exception-spanning alternative report](https://github.com/eunomia-bpf/ebpfos/blob/c7172f31fc4a88131433bb40e769e57c4a2655a0/archive/experiments/u-imports/SECTION-CONVENTIONS-EXCEPTION-ALTERNATIVES.md) kept both outer labels and the original fixup entry around the selected instruction. It selected 231 FSRM-absent string-copy sites and left eleven unknown FSRS sites untouched until the fuller feature capture. The selected real `xfpregs_set` IR verified with its type-3 exception entry. The 259→260 object/94→94 admission aggregate gained an unrelated root; no affected direct root gained either result. Raw: `results/u-sections-20261003/{canonical,canonical-exalt}/`; [recovered stage outcomes and limits](../history/data/u-sections-20261003.tar.gz.md). Variant selection is not fault lowering. CONFIG_JUMP_LABEL and CONFIG_BUG were disabled in this image, so their absence supplied no coverage of those conventions.

## Root cause

The 2026-10-10 constant-section findings have separate records:
[writable rodata](elf-rodata-name-is-not-immutability.md),
[NOBITS without file contents](elf-nobits-is-not-file-backed-literal.md),
[stores needing real writable data](mc-literal-store-needs-writable-binding.md)
and [complete read spans](mc-literal-needs-complete-access-span.md).
Each retains the same failed/final controls and zero image-gain scope; section
classification alone supplies neither immutable bytes nor memory authority.

Inference: an encoder’s acceptance was mistaken for correct classification of text versus metadata. Feature and exception meaning belonged to the section interpreter first.

## Options and trade-offs

Dropping sections cheaply enables codegen but loses alternatives, lock annotations or fixups. Refusing them is honest but leaves large clusters blocked. A generic configured section interpreter plus MC instruction lowering requires more effort and careful pass order, fits P1/P4 and preserves stock checking. Speed cannot be inferred from host controls.

Keeping fault labels and their configured handler when selecting an alternative costs CFG/section analysis but preserves the remaining instruction and fixup obligations. Removing records merely to let the backend emit would discard Linux effects. Retaining original form metadata helped the historical rule lookup; restoring that lookup alone is not a current semantic proof. Today C++ section interpretation and MC lifting must preserve active source instructions, flags, ordering and fault behavior under unchanged stock checks. The load-only counts and focused native CFG controls establish no runtime-speed benefit, full patch-site handling or fault execution. [Metadata and exception-alternative reports](../history/data/u-sections-20261003.tar.gz.md), [Design Compilation and P4](../../docs/design.md).

## Decision and rule location

[Design Compilation](../../docs/design.md) interprets alternatives, exception tables, jump labels and bug tables from the source headers.

## Notice it early

Test push/pop section sequences, nested directives and metadata-only blocks. Check the feature-selected instruction stream before claiming binding.

## Related lessons

[explicit relocations](explicit-relocations.md), [exception table types](exception-table-types.md), [configured machine features](configured-machine-features.md).

## Existing section interpretation before a loop prototype

The [xstate-size prototype](../experiments/proto/archive/loops/xstate-size-verified-steps/README.md)
retains an instruction-only preflight in
`results/proto-xstate-size-20261014-preflight/`: changed2/unmapped1 leaves the
actual auxiliary feature `callbr` unresolved. Running the existing section
interpreter first, with explicit capability234=1, gives changed2/unmapped0.
The native original retains the real auxiliary test and matching fixture CPU
data (byte77/mask4); no decoder, operation or native entry is added. The final
separate KVM pair in `results/proto-xstate-size-20261014-02/` matches2,280
originals/4,560 compiled comparisons with unchanged limits. This is configured
private-data execution, not a guest capability census or a capability-zero
control. An unresolved section branch is not evidence that a new instruction
implementation is needed.


The October16 [native bitfield boundary audit](../experiments/p-asm-files/native-bitfield-results-20261016/analysis.md) finds four primary jumps printed near _einittext even though their targets belong to executable .altinstr_aux. The function symbol covers60 instructions; four three-instruction auxiliary paths bring the scoped graph to72. Compare all auxiliary branches back to hot offsets and all eight .altinstructions feature/length/replacement records. Both original and C export match, including replacement targets, after relocation; symbol extent alone would omit12 instructions. No section or branch bytes are rewritten by this diagnostic.
