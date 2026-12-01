# Checked multiplication acquired a wide libcall after IR lowering

An operation that fits in a source integer can require wider arithmetic during backend legalization. Repairing explicit wide IR alone leaves that later expansion unsupported, and discarding the overflow result would change Linux's predicate.

## What happened

On 2026-10-10 [779078b2](https://github.com/eunomia-bpf/ebpfos/commit/779078b2),
inlining the bound `tnum_mul` call removed the first aggregate-return failure
in `adjust_scalar_min_max_vals`, but LLVM 18 BPF still synthesized four
unsupported `__multi3` calls from `llvm.smul.with.overflow.i64` during code
generation. An earlier pass scanning explicit wide IR operations could not
see arithmetic introduced later by the backend. The native two-result
intrinsic itself therefore needed lowering, independently of function calls.

The late ABI pass now keeps both scalar results explicit for integer widths
1–64. Narrow products fit exactly in a 64-bit intermediate; larger products
use 32-bit limbs for their high word. Signed magnitudes and their limits use
modular arithmetic, including the signed minimum. Each input is frozen once
before repeated uses; native targets, vectors, wider types and other
intrinsics retain their existing behavior. This costs instructions rather
than changing verifier rules or inventing a callable result buffer.

Evidence: `results/v-overflow-results-20261010.tar.gz`,
`adjust-baseline-codegen.log`, `adjust-lower.log`, `adjust.o`,
`host/summary.json` and `differential-corner/`. Exact baseline/candidate ABI
plugins differ only by this lowering. The selected verifier body emits
1,701 slots; its execution/admission remain for WK. The host comparison uses
the unchanged LLVM intrinsics as oracle, including exhaustive byte inputs.
The recorded comparison matched 4,096 separate native/BPF KVM pairs across
six output words, including 64 signed-minimum × −1 cases. Three globals
admitted with 452 processed instructions; 214,380 host pairs included
exhaustive byte inputs. These results concern the arithmetic control, not
execution of the 1,701-slot verifier body. Earlier failed attempts remain:
the encoded BTF source name missed a harness check, and
[selected constant-table addresses](selected-constant-table-addresses.md)
lost verifier bounds. The final control uses a scalar branch for the
signed-minimum input while keeping multiplication exports unchanged and global.

Implementation: `tools/componentizer/component_link/overflow_results.h`,
called by `abi_debug_pass.cpp`; outcomes are in the short
[type-rule table](../../experiments/v-verifier/WHOLE-IMAGE.md).

## Earlier explicit wide arithmetic

The same unsupported library-call boundary appeared before the end-state design. [595d8769](https://github.com/eunomia-bpf/ebpfos/commit/595d8769) and the [whole signed comparison report](../history/toolchain-before-end-state/m3-busybox-set/wide-mul-round.md) lowered `vruntime_eligible`'s explicit signed i128 product comparison into exact high/low 64-bit words. Host checks covered all four comparisons, 343 edge triples and 100,000 seeded triples. Matching KVM moved 101→102 emitted objects but stayed 12 admitted: the new object next rejected its synthetic NULL memory input. Raw: `results/m3-busybox-wide-20261002.tar.gz`.

On 2026-10-03 [8f6cd71e](https://github.com/eunomia-bpf/ebpfos/commit/8f6cd71e), the [unsigned PELT report](../history/toolchain-before-end-state/m3-busybox-set/WIDE-MUL-SHIFT.md), lowered the source's u64-by-u32 product shifted by 32 using exact limb arithmetic, including final truncation. All 400,024 host products matched. Paired four-vCPU KVM emitted 213→219 objects but stayed 59 admitted; all six new roots stopped on static-call extern BTF before verifier admission. Raw: `results/m3-wide-pelt-20261003/`. These explicit-IR repairs could not cover the later overflow intrinsic whose wide operation was introduced during backend expansion.

## Root cause

The BPF backend's legalization introduced unsupported wide arithmetic library calls. An explicit-wide-IR pass sees existing wide operations, but cannot see those introduced later from a narrower intrinsic.

## Options and trade-offs

Faithful limb lowering costs emitted instructions and compiler arithmetic work but preserves full widths, signed limits and source predicates. Truncating intermediate values or changing predicates would alter Linux behavior. A native arithmetic wrapper changes the compiled closure and is retired; raising verifier budgets cannot implement a missing arithmetic operation. Lowering both the visible wide operation and the originating intrinsic fits today's [C++ compilation design](../../docs/design.md), with unchanged stock checks. Host equality and emission establish neither admission nor kernel performance.

## Decision and rule location

[Design Compilation](../../docs/design.md) owns faithful ordinary arithmetic; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verification and honest scope. Repair the IR operation that causes legalization, then report the next actual load or execution failure.

## Notice it early

Inspect both pre-codegen IR and emitted backend diagnostics. Include sign minima, limb boundaries, carries and final truncation, and compare against unchanged native operations. Keep host arithmetic correctness, stock admission and source execution as separate results.

## Related lessons

[Public aggregate calls](public-aggregate-call-binding.md), [native BPF call ABI](bpf-call-abi.md), [selected table addresses](selected-constant-table-addresses.md), [constant-storage address chains](constant-storage-address-chains.md), [global verification attribution](global-verification-attribution.md).
