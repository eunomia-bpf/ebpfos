# Native entry instrumentation survived retargeting to BPF

A native backend attribute can cause BPF code generation to request a target-specific instruction even when no inline assembly remains. Such a failure is not an unsupported source assembly operation or a stock-verifier rejection.

## What happened

On 2026-10-05 [92b0aae1](https://github.com/eunomia-bpf/ebpfos/commit/92b0aae1) and [the unified compiler record](../history/runtime-before-end-state/UNIFIED.md#2026-10-05-compiler-integration) identify `MCInst 26` as LLVM 18's `FENTRY_CALL`. Linux's `fentry-call=true` attribute survived retargeting. The baseline emitted one of 1,031 objects, with 386 first codegen failures naming that instruction. The lifter removed native CPU/patchable-entry/fentry instrumentation attributes and restored the census's early section/machine/lifting order. The combined paired result emitted 369 objects, with zero `MCInst 26` failures and no lost baseline object; 362 former instances emitted BPF, 23 reached another codegen failure and one failed earlier. No admission or execution was measured there. Raw: `results/r-unified-fentry-20261005/`; the interrupted order-only attempt remains `results/r-unified-lowering-order-20261005/INCOMPLETE.md`.

The independent 2026-10-05 [V source-record record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-SOURCE-RECORDS.md) identifies the frozen C++ retargeting planner as `dfb3b868`. The [same-input import report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md) uses that cleanup before ordinary BPF codegen: the 101 selected type roots had 100 captured units, with 23 former instrumentation failures clearing; 100 objects loaded, zero admitted. This preserves the compiler-stage effect without crediting metadata/type admission. Raw: `results/v-btf-imports-20261005.tar.gz`. Decode the actual LLVM instruction number before labeling it an ALU32 or source-assembly failure.

The separate October 5 [LK unit-assembly analysis](../history/data/lk-cpp-units-20261005.tar.gz.md) retains a pre-lowering llc failure on `can_vma_merge_left`, also `Not supported instr: <MCInst 26>`. It assembles three cached canonical VMA units (`can_vma_merge_left`, `can_vma_merge_right`, `is_mergeable_anon_vma`) with two context entries. The [source/entry ABI extract](../history/data/lk-cpp-units-20261005.tar.gz.source-entry-abi.csv) retains source calling convention 8, i1 results and entry convention 0. Applying the recorded section/machine/lifting/indirect/defined-ABI passes and validating entries then emits BPF ELF. The [host assessment and first failure](../history/data/lk-cpp-units-20261005.tar.gz.host-observations.csv) establish that compiler-stage difference, with no stock load. Unlike the isolated `rw_verify_area` diagnostic, this multi-pass repair does not identify which individual lowering caused the VMA improvement. Its native/context entry transport is retired; the applicable lesson is to compare the complete actual compiler preparation before assigning a backend failure to source operations.

## Root cause

The retargeted module retained a native backend instrumentation request. A matched `rw_verify_area` diagnostic had no inline assembly in its final IR yet failed before attribute removal and emitted BPF afterwards. The record distinguishes that cause from the twenty remaining register-constraint errors.

## Options and trade-offs

Removing source instructions or repairing ELF afterwards would alter or conceal behavior. Removing backend-specific entry instrumentation during compiler retargeting is small compiler work and preserves the source body in the cited control. Explicit source calls and semantic effects still require faithful compilation; this repair is not permission to remove tracing or arbitrary attributes. Keeping the native attribute is faithful to the old backend option but cannot produce a BPF entry. Current [Design compilation](../../docs/design.md) requires ordinary BPF output and actual compiled call boundaries, under unchanged stock verification. No runtime speedup or admission follows from object emission.

## Decision and rule location

The C++ lifter owns native-attribute cleanup before BPF codegen. [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits bytecode hiding and false stage claims; the design owns full source fidelity. General remaining assembly/entry failures stay open.

## Notice it early

Decode the backend instruction number with the actual LLVM version, inspect target attributes and reproduce emission on IR without inline assembly. Count object emission separately from stock load and execution.

The October 10 [unit-context cache control and CSV](../history/wk-runs/wk-20261010T110731Z-unit-context.md) initially invoked bare `llc-18` on the real extracted `to_ratio` unit. It aborted with `MCInst 26` while the input still carried `fentry-call=true`; the compressed script, original invocation and failure are retained under `results/wk-20261010T110731Z/unit-context/`. The corrected diagnostic uses all six stages of the active frozen compiler, producing its byte-identical full-run object and then restoring that complete terminal result. This recurrence is a diagnostic-prefix error, not a new product instrumentation rule or verifier result.

The reverse host-only retarget in the [integer-field ABI controls/CSV](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
kept `target-cpu=v3` from BPF input and failed x86 code generation. Removing
backend CPU/features/tuning attributes in that diagnostic allowed 480 paired
field/effect observations. The failed host build remains compressed and
supplies no KVM evidence or product change.

The October 11 [finite-symbol result control/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
initially omitted `p-x86-lower` from its scoped diagnostic and hit `MCInst 26`
on five bodies. The normal retargeting recipe emitted both arms of all seven
initial controls; the final rule's three eligible core pairs also emitted.
Those objects establish compilation only. The failed abbreviated recipe is
retained in `results/v-finite-symbol-results-20261011.tar.gz`.

The October 12 [CR4 native-boundary differential/CSVs](../../experiments/p-asm-files/native-cr4-differential-20261012.md)
hit the same LLVM 18 `FENTRY_CALL` in a diagnostic source recipe even though
its entry had `__no_profile` and the imported IR had no inline assembly.
`__no_profile` did not remove `fentry-call=true` inherited from `-pg -mfentry`.
Dropping native entry-instrumentation flags for this BPF diagnostic fixes
emission; the existing product retargeting cleanup remains unchanged. The
initial IR/codegen log is retained compressed. Extraction also explicitly
retains the output global definition, rather than leaving an external reference.
The corrected separate guests match all 4,096 read-boundary observations;
that execution result does not credit original-body admission.

The [October 13 core ABI source check/CSV](../../experiments/v-verifier/CORE-ABI-CHECK-20261013.md)
repeats this trap: direct packet/type/ABI lowering reaches five arguments but
bare codegen retains `FENTRY_CALL` and aborts. ABI debug cleanup alone does not
remove it. Including the existing instruction stage emits `__next_mem_range`
and its actual helper without another rule. This is scoped host emission,
with no original admission or KVM claim; failed and corrected stages remain raw.

The [October 19 file-policy preparation](../../experiments/eval/agent-atime-20261019/analysis.md) repeats the omitted-prefix trap: extracting `atime_needs_update` from the linked image leaves `fentry-call=true`; LLVM 18 rejects MCInst26. Reusing the census's existing matching-image KOperation binding and `p-x86-lower` prefix removes native instrumentation and emits the body. An attempted text-assembly detour was diagnostic only and was removed; MCInst26 here was not evidence that inline KOperation bytes required another backend. Raw `results/wk-agent-atime-20261019T041236Z/prepared-v0-5/13456/component/codegen.log.gz` and later `retarget*.json.gz` retain the distinction. Fresh current-image verification then independently rejects a scalar path-pointer load at PC39; host emission is not admission. No product attribute rule or verifier change follows.
