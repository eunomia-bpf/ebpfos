# Discarded bitfield widths made a valid aggregate appear overlapping

The integer storage type of a bitfield is wider than the field's occupied bit span. Discarding BTF bitfield widths makes neighboring fields appear to overlap and can falsely reject the native register ABI.

## What happened

On 2026-10-05, 84195ae9 recorded choose_new_asid: native BTF describes a four-byte new_asid with 16-bit asid and one-bit need_flush, while matching LLVM returns i32. The parser had treated both fields as full-width integers. Retaining separate bit widths and checking actual spans resolved one signature, 1,016→1,017, and emitted one real-entry object. Three bitfield regressions and a Clang x86-64 fixture checked the repair. These were host diagnostics; no stock admission or composed execution was measured. Raw: results/m3-bitfield-abi-20261005/. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Root cause

The dated report identifies discarded member widths in the route parser. Inference: allocation storage and member occupancy were conflated. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Options and trade-offs

Retaining bit spans permits the evidenced small integer-only aggregate ABI without erasing source layout. Blindly selecting an integer by total size misses overlap, alignment, pointer/float and padding distinctions. Keeping every aggregate unsupported loses valid native input coverage. Exact span and actual LLVM-prototype checks cost parser/compiler work, preserve field/type-version information, and fit today's generic call lowering under unchanged stock verification. No runtime speedup follows from signature resolution. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Decision and rule location

The parser kept bitfield widths; unsupported, malformed, overlapping, unaligned and larger layouts stayed rejected. [Design Types and layouts and Compilation](../../docs/design.md) owns source layout separately from the lowered register ABI. The observed parse defect was fixed; general aggregate-call compilation remains **open**. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Notice it early

Test adjacent bitfields sharing integer storage and compare the real configured LLVM prototype. Include overlapping/malformed spans and mixed pointer or float records as negatives. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

On 2026-10-16, the native storage matcher encountered the same distinction while comparing actual `sched_dl_entity` DWARF with BTF. It now compares member bit widths and offsets separately from the complete integer/enum storage type and enclosing allocation. Seven representative objects pass; mismatched spans, storage types, contracts and unsupported legacy offsets refuse. One native object description is recovered, while all 827 scheduler bodies and the complete 113-root BusyBox storage group retain their previous outcomes. The next `init_mm` comparison stop is an `hrtimer` function-pointer prototype; this is host compiler evidence, not admission. [Analysis and CSV](../archive/experiments/u-imports/bitfield-native-storage-20261016/analysis.md).

The October18 [native record-register audit/CSVs](../experiments/p-asm-files/record-registers-20261018/analysis.md) distinguishes logical record arity from physical integer words:four tnum functions already use the correct three/four x86 argument registers. Their native records have exactly one/two contiguous full64-bit integer members;the read-only compiler audit checks original logical layouts and initial debug fragments before cold matching accepts that transport. Pointer/float fields,padding,bitfields,stack inputs and parameter contracts stay refused. A fifth source reconstructs its record with stores and lacks this initial-fragment evidence;equal word widths alone do not admit it.

The October19 [fixed-transfer replay/CSVs](../experiments/v-verifier/ENTRY-FIELD-MEMORY-20261019/analysis.md) finds that LLVM memcpy/memmove expansion can cross ordinary BTF field ends as well as bitfield spans. Splitting at both operands’ field boundaries advances5 of22 saved crossed-member stops and admits tty_change_softcar. Padding is still a byte of the LLVM transfer but is not a BTF field:load_weight,prepend_buffer andfile_operations then refuse at padding. The pass retains those bytes and refusals;dropping padding without a source-level proof would change the IR operation. dup_iter moves to an earlier padding stop and receives no advance credit. Ordinary fixed transfers only;atomic/volatile transfers and overlapping bitfields remain untouched.


The [October20 stopped-workstream handoff](../experiments/v-verifier/FIELD-FILLS-HANDOFF-20261020/analysis.md) freezes nine remaining member-crossing failures. The existing fixed-transfer lowering handles memcpy/memmove but excludes memset; an unapplied extension and eleven host controls are preserved for the successor. Baseline tool builds alone establish no candidate admission, differential result or link gain. Preserve all fill bytes, including padding, and normal pointer-store/write-authority checks when evaluating this recurrence.
