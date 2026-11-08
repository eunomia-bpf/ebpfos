# A Boolean control read the whole return byte instead of the declared bit

A raw LLVM function returning `i1` need not supply the same upper return-register bits as a C-compatible Boolean function. Calling it through a foreign-function interface that reads a whole byte can report mismatches even when the lowered Boolean value is correct.

## What happened

On 2026-10-10 [3061e803](https://github.com/eunomia-bpf/ebpfos/commit/3061e803) retained the failed ACPI table-predicate host control. Its raw LLVM declaration lacked native `zeroext` on the `i1` return, while `ctypes.c_bool` interpreted all of AL. All 256 compared low bits matched; 62 false values still had nonzero upper AL bits. Adding the C-compatible `zeroext i1` result declaration made the 1,802-pair storage/predicate host control pass. Evidence: [analysis and CSV](../../experiments/v-verifier/ACPI-REGRESSION-20261010.md), `results/v-acpi-regression-20261010.tar.gz` members `i1-ffi-diagnostic.json`, `storage-test/source.ll` and `storage-test-final/summary.json`. This ABI diagnosis is host evidence, distinct from that report's separate 4,096-pair KVM control.

## Root cause

The diagnostic mixed a one-bit LLVM result contract with a C Boolean calling contract. The mismatch was outside the table lowering: low-bit comparisons isolated the intended result, and the corrected native declaration supplied the missing interface promise. The cited diagnostic establishes that explanation; it does not excuse mismatches at correctly declared source interfaces.

## Options and trade-offs

Masking the returned byte diagnoses the bit computation but bypasses the interface under test. Declaring the real C-compatible result ABI gives the host oracle a defined contract and costs no product semantic change. Changing the compiler to clear upper bits solely for this malformed oracle would add unnecessary operations and conceal the control defect. LLVM/C ABI matching requires test effort; Linux fidelity, unchanged stock acceptance and runtime performance remain separate obligations under [Design P2/P3/P4](../../docs/design.md). A passing host control alone supplies no admission.

## Decision and rule location

[The constant-storage host control](../../tools/componentizer/idioms/test_constant_storage_tables.py) owns its declaration and FFI match. [Design Measurement](../../docs/design.md) owns the difference between diagnostics and execution evidence. The independently checked global input-width rule remains in its [scalar-entry idiom](../history/idioms/scalar-entry-extension.md); input normalization and this host result declaration are different boundaries.

## Notice it early

Compare the declared result type and extension attributes with the consumer's ABI before changing lowering. Include true/false results and inspect both the meaningful bit and the full register byte. Retain the malformed and repaired controls so a passed FFI test cannot obscure the original failure.

## Related lessons

[Independent scalar inputs](scalar-entry-extension.md), [physical void result BTF](physical-void-result-btf.md), [narrow scalar diagnostic coverage](narrow-scalar-differential-driver.md), [immutable record predicates](immutable-record-sentinel-predicates.md).

## Native tracing return word, 2026-10-14

The [RT page-fault differential](../archive/experiments/rt-component-runtime/native-entry/fault-analysis.md) reaches a related observation boundary in real KVM. Both original C declarations correctly retain `zeroext i1`, but a native fexit observer reads its 64-bit context word as a Boolean. The native `fault_in_kernel_space` sequence loads the task limit into RAX and then uses `setbe %al`; false results can retain RAX=140737488351232 with AL=0. Reading the whole word makes 32 of 96 comparisons wrong although the compiled source predicate agrees with Linux's declared Boolean value.

The corrected observer reads the declared eight-bit return and separately records the entire word. All 96 classifier/signal results then match separate native/compiled KVM, with all 32 nonzero-word/false-byte observations retained. The import checker also correctly refuses a BPF-target declaration that drops the native return-extension attribute: both units now start with the same C ABI and use the existing target lowering before checked linking. No source, prototype check or verifier condition is weakened. Raw failed/corrected pairs: `results/rt-busybox-fault-20261014-04/` and `-05/`; [return records](../archive/experiments/rt-component-runtime/native-entry/fault-data/fault-return-words.csv). This is declared native return-width handling; the older raw-i1/FFI byte case remains distinct.

## Procfs observer recurrence, 2026-10-16

The [EV procfs permission experiment](../../experiments/eval/coverage/proc-analysis.md) repeats this native-tracing boundary. Its first fexit observer accepts only a whole-register value0/1 even though `has_pid_permissions` returns an 8-bit C bool. All 16 native/compiled permission cases pass, but the observer retains only 221,190/393,222 native and 209,250/356,706 compiled exits. Keep those two successful workload guests as incomplete observations, not compiler mismatches.

Only the counted controls repeat. Reading the declared low byte and separately classifying upper bits records every 393,222 native and 350,484 compiled return;319,488 false returns have nonzero upper bits. Every case and scalar level matches the controlled credential/mount setup, and both copies execute all 16 cases. The changed concurrent compiled entry total is a fresh window, not an effect of fixing the probe. The kernel body, ABI declarations, verifier/JIT and authority stay unchanged. Raw `results/ev-eval-20261016-26/initial-counter-attempt/` and corrected `coverage/` retain both attempts, with the [counter extract](../../experiments/eval/coverage/proc-counter-attempts.csv). Normalize to the declared observation width and retain the raw upper-bit class; do not clear source registers to satisfy the observer.


The [independent WK readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/ev26-readback.md) redecodes the actual corrected per-CPU buckets:all743,706 returns match the16 controlled policy cases,including319,488 false-byte/nonzero-upper-word observations. Both initial deficits remain explicit and the changed compiled window total is not attributed to the width repair. This adds bounded actual predicate/application coverage for one already linked body,with no new per-call timing or source-register normalization.

## Direction-argument review recurrence, 2026-10-16

The [EV concurrent call-span experiment](../../experiments/eval/coverage/exec-call-analysis.md)
initially normalized the Boolean return but tested the merge-direction argument
as a full register. Review caught the inconsistent observation width. No actual
wrong-direction count is established: upper argument bits were not recorded.
Keep all four successful initial observed guests and their source as diagnostics;
only four observed guests repeat, with both argument and result read at the
declared eight-bit C Boolean width. The four ordinary workload guests remain.
[The attempt CSV](../../experiments/eval/coverage/exec-call-observer-attempts.csv)
separates these scopes. Corrected observations retain 122,880 samples, with
31 context-switch exclusions. Different guest timings are not attributed to
the mask, and no kernel declaration, source body or verifier/JIT rule changes.
Raw: `results/ev-eval-20261016-32/initial-observed/`, `initial-observer/` and
`observed/`. This is a review correction at the tracing boundary, distinct
from the earlier observed false-return mismatch and malformed raw-i1 FFI.
