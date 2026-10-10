# Discarded bitfield widths made a valid aggregate appear overlapping

The integer storage type of a bitfield is wider than the field's occupied bit span. Discarding BTF bitfield widths makes neighboring fields appear to overlap and can falsely reject the native register ABI.

## What happened

On 2026-10-05, 84195ae9 recorded choose_new_asid: native BTF describes a four-byte new_asid with 16-bit asid and one-bit need_flush, while matching LLVM returns i32. The parser had treated both fields as full-width integers. Retaining separate bit widths and checking actual spans resolved one signature, 1,016→1,017, and emitted one real-entry object. Three bitfield regressions and a Clang x86-64 fixture checked the repair. These were host diagnostics; no stock admission or composed execution was measured. Raw: results/m3-bitfield-abi-20261005/. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Root cause

The dated report identifies discarded member widths in the route parser. Inference: allocation storage and member occupancy were conflated. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Options and trade-offs

Retaining bit spans permits the evidenced small integer-only aggregate ABI without erasing source layout. Blindly selecting an integer by total size misses overlap, alignment, pointer/float and padding distinctions. Keeping every aggregate unsupported loses valid native input coverage. Exact span and actual LLVM-prototype checks cost parser/compiler work, preserve field/type-version information, and fit today's generic call lowering under unchanged stock verification. No runtime speedup follows from signature resolution. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Decision and rule location

The parser kept bitfield widths; unsupported, malformed, overlapping, unaligned and larger layouts stayed rejected. [Design Types and layouts and Compilation](../design.md) owns source layout separately from the lowered register ABI. The observed parse defect was fixed; general aggregate-call compilation remains **open**. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).

## Notice it early

Test adjacent bitfields sharing integer storage and compare the real configured LLVM prototype. Include overlapping/malformed spans and mixed pointer or float records as negatives. [Whole bitfield ABI record](https://github.com/eunomia-bpf/ebpfos/blob/84195ae9/experiments/m3-components/UNIFIED-BITFIELDS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/84195ae9).
