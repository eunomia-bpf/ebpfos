# Exception-table types had different recovery semantics

Kernel exception metadata describes what a fault does to status, values and continuation. Collapsing all fixup types into one behavior changes Linux semantics.

## What happened

The starting lessons cites [7ebc90da](https://github.com/eunomia-bpf/ebpfos/commit/7ebc90da), [87fc5a70](https://github.com/eunomia-bpf/ebpfos/commit/87fc5a70) and [032cd541](https://github.com/eunomia-bpf/ebpfos/commit/032cd541): type 3 reports fault status, type 20 zero-pads a word load whose first word must be readable, and type 9 covers MSR access. The [P KOperation archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) and [user-copy design](../history/idioms/user-copies.md) retain October instruction/section requirements.

The 2026-10-10 combined CR3 matcher initially used the MC parser's default
mode, which returned two instructions while ignoring an attached `__ex_table`
section. Its negative control caught the lost metadata. The final rule uses
instruction-only parsing with strict instruction metadata and refuses that
site. Evidence: `results/p-combined-cr3-20261010.tar.gz`,
`controls-first.log` and `controls-final.log`; [counts](../../experiments/p-asm-files/combined-cr3-20261010.csv).
This does not supply fault semantics for control-register entry code.

On October 3 at 21:41 UTC, [52a3e325](https://github.com/eunomia-bpf/ebpfos/commit/52a3e325eea72a99dc5b978b972c544f2f187630) recorded the scalar `EX_TYPE_UACCESS` load lowering. Its [whole source report](https://github.com/eunomia-bpf/ebpfos/blob/52a3e325eea72a99dc5b978b972c544f2f187630/archive/experiments/u-imports/SECTION-CONVENTIONS-EXCEPTION.md) identifies the handler as type 3 and explicitly notes that `copy_from_kernel_nofault` uses it too. The handler number does not identify the pointer's address domain. Five roots each had four loads lowered; the named stage `canonical-ex4` stayed 260 emitted/94 admitted out of 999, with unrelated object outcomes exchanged. Raw: `results/u-sections-20261003/{canonical-ex4,ex-focused}/`. Those load-only synthetic entries establish no execution of the original fault path.

The October 10 [0124220c recovery](https://github.com/eunomia-bpf/ebpfos/blob/0124220c66fd791a5dfb5a6f9e804095382db93c/docs/history/data/u-sections-20261003.tar.gz.md) called this “type-4 exception lowering.” That label disagrees with the source report; the recovery analysis now says scalar-load exception lowering. No cause for the mislabel is established, and the saved stage name is not a header-defined handler number. The later [conditional-effect lesson](nofault-reader-effect-order.md) records the separate repair for an unnecessary second read. These are reporting and effect-order distinctions, not a changed kernel exception definition. [Current recovery and saved data](../history/data/u-sections-20261003.tar.gz.md).

## Root cause

The separate [safe MSR storage-effect lesson](safe-msr-callback-effects.md) records [3b74b97b](https://github.com/eunomia-bpf/ebpfos/commit/3b74b97b)'s 2026-10-10 classification: unchecked logging handlers retain their effects, while valid safe register-output recovery narrows storage effects. Host analysis is not instruction execution or fault recovery.

Inference: common metadata syntax encouraged a common fixup interpretation, although the kernel headers assign distinct semantics.

The 2026-10-10 scoped `sized_strscpy` check separates descriptor availability from recovery implementation. Canonical BTF binds 25 descriptors and lacks `fault_mov64`; the existing L1 `fa4111f7e` binds 59, supplies it, and the same extracted body compiles. Stock KVM on that matching L1 then rejects the named body at instruction 21: `R2 pointer arithmetic on mem_or_null prohibited, null-check it first`. The remaining failure is pointer typing, not a missing MOV rule. Evidence: `results/p-regression-routing-20261010.tar.gz` (`summary.json`, `matching-l1.json`, `sized-verdict.json`, raw KVM records). This is a load-only result, with zero new admissions; the alternate image is not the canonical WK headline.

The separate [REP word-count lesson](rep-word-count-versus-byte-footprint.md)
records the 2026-10-10 count-to-byte overflow proof and outlined-helper range
failure. It preserves remaining words, byte addresses and the actual aggregate
return barrier; successful family comparisons do not cover real faults/MCE.

## Options and trade-offs

A generic zero-on-fault rule is cheap and may be verifier-friendly, but loses source errors or readability preconditions. Keeping raw assembly preserves source intent but blocks BPF codegen. Interpreting the kernel’s actual section conventions costs compiler effort and permits precise instruction lowerings or KOperations. It fits P1/P4; fault tests must compare partial outputs and recovery status, and performance is still measured per family.

Selecting a reader solely from this handler number is cheap but can choose the wrong address space. Retaining the actual source address domain and the configured handler's register/status/fixup behavior requires pointer and CFG analysis; trying both nofault readers additionally needs faithful conditional effects and cannot establish general instruction-fault equivalence. Correcting a prose label costs only reporting work and preserves the stock verdicts; no runtime performance gain follows. Today's [Design P4, Compilation and Verification](../../docs/design.md) requires source-faithful exception behavior, and complete compiled fault recovery remains **open** in [implementation.md](../../docs/implementation.md). [Recorded scalar-load scope](../archive/experiments/u-imports/SECTION-CONVENTIONS-EXCEPTION.md).

## Decision and rule location

[Design Compilation](../../docs/design.md) interprets exception tables from kernel headers; P4 preserves source fault behavior.

## Notice it early

Read the exact configured exception type and handler before lowering. Include boundary and inaccessible-memory controls.

## Related lessons

[inert exception records](inert-exception-records.md), [linked MC branch PCs](linked-mc-pcs.md), [fault semantics](fault-semantics.md), [nontext sections](nontext-sections.md), [explicit relocations](explicit-relocations.md), [REP word versus byte extent](rep-word-count-versus-byte-footprint.md).

The [type-9 RDMSR step/CSV](../../experiments/p-asm-files/rdmsr-unchecked-20261011.md)
retains `EX_TYPE_RDMSR=9`, whose handler clears full AX/DX and shares its
once-warning/stack state. Substituting safe type 11 loses observable logging.
A private typed status selects compiled recovery without assigning a source
error register; balanced native stack packing avoids SHL/OR flag clobbers.
Five type-9 and the existing type-1/11 compiler methods pass. Native/JIT
fault-frame addresses remain distinct; a compiled handler closure is open.

The [type-8 WRMSR step/CSV](../../experiments/p-asm-files/wrmsr-unchecked-20261012.md)
keeps `EX_TYPE_WRMSR=8`: unlike type 9, it leaves full AX/DX unchanged;
unlike safe type 10, it assigns no source error register and retains the
shared once-warning/stack handler. Private fault status selects the original
continuation. MOVs through a balanced native stack slot split the full input
without SHR flag changes. The family uses unchanged-value EFER writes and
invalid-index requests, avoiding transient TSC_AUX or GS state.

## A recovery refusal also erased a DF fact, 2026-10-12

The [protected-CALL DF step/CSV](../../experiments/p-asm-files/protected-call-df-20261012.md)
finds that execution decoding's type-3 CALL refusal made the direction
analysis forget DF after an otherwise proved call. Direction-only decoding
now inspects the original CALL/fixup while execution decoding retains the
separate lowering requirement. The configured header identifies type 3 as
UACCESS; FAULT is type 2. A draft comment confusing those names was corrected.
Serial source controls also need real linked callee summaries: an image-free
fixture supplies none, and observed changed pointer results still refuse.
Seven controls and 1,024 separate-native KVM pairs pass; actual CALL faults
remain untested. Thirty-three paired original-body diagnostics emit nineteen
more bodies, with original admission left to WK. Raw retains the initial
RSP-count, pointer-observation and missing-summary constructions.
