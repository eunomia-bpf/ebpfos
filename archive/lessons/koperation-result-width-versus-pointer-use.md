# A later dereference did not make every machine result a pointer

The old request packer selected machine-operation results for pointer substitution from their later uses without first distinguishing void, narrow scalar and pointer-sized results. A use search cannot turn an operation with no result, or a narrow integer result, into a source pointer. Conversely, pointer-sized bits alone do not establish a stock-verifier capability. [August 27 classification repair](https://github.com/eunomia-bpf/ebpfos/commit/86e274856d7ae6a9e36276154e5f0df01d6f7e8f).

## What happened

On 2026-08-27 [86e27485](https://github.com/eunomia-bpf/ebpfos/commit/86e274856d7ae6a9e36276154e5f0df01d6f7e8f) added `koperation_result_can_be_pointer` before the existing dereference-use predicate. For the historical 64-bit target it excluded `void`, `i1`, `i8`, `i16` and `i32`; `ptr` and `i64` remained candidates. It read a semantic signature, or a read's value type, and treated a write as void when no signature supplied a result. It also removed a `branch:` result prefix and handled the supported aggregate fields: an aggregate remained a candidate only if a field was `ptr` or `i64`. Missing or unsupported KOperation descriptors refused instead of guessing. Non-KOperation providers still returned true from this filter. These are the actual historical predicate's limits, not a general rule that every narrow integer can never participate in address construction. [Whole patch](https://github.com/eunomia-bpf/ebpfos/commit/86e274856d7ae6a9e36276154e5f0df01d6f7e8f).

The [surrounding packer](https://github.com/eunomia-bpf/ebpfos/blob/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3/tools/component-gen/target_upstream_jit_request.py) used the candidate set to route selected operation results through a synthetic map-value-returning body. Inference: the new filter prevents those excluded result ABIs from taking that route; it does not make the remaining `i64` results genuine pointers or preserve their original values. The commit contains no dedicated regression or execution data, so this lesson records a source repair with no measured admission or performance gain. The [then-current design](https://github.com/eunomia-bpf/ebpfos/blob/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3/docs/design.md) still allowed native migration scaffolding; that packer and result substitution are excluded by today's [design](../../docs/design.md).

## Root cause

The consumer-based classification omitted the producer's actual result contract. The shared BPF return register was treated as though any later access could describe the earlier operation's result, despite different ABI widths or no source result at all. A separate [register-intrinsic width lesson](register-intrinsic-width-binding.md) concerns selecting the machine encoding itself; this problem concerns deciding which produced value was a pointer candidate. [Predicate insertion](https://github.com/eunomia-bpf/ebpfos/commit/86e274856d7ae6a9e36276154e5f0df01d6f7e8f).

## Options and trade-offs

Classifying only by downstream dereference is simple but can invent source results. Filtering by the real signature is inexpensive and removes this specific ABI mismatch, with no new instruction cost shown by the patch. Treating all 64-bit values as pointers still changes numeric results and cannot establish verifier authority. Faithful C++ LLVM lowering must preserve the actual result, aggregate placement and uses, and obtain pointer authority from a valid producer/storage protocol. That is more compiler effort and can expose unresolved stock rejections, but fits Linux fidelity and unchanged stock semantics. Leaving unsupported ABIs unresolved loses coverage honestly; no runtime performance comparison was reported. [Historical implementation](https://github.com/eunomia-bpf/ebpfos/blob/4b676c9b98a62b3e5d4b8e46c0b2a999e50defd3/tools/component-gen/target_upstream_jit_request.py), [design P1–P4/P6](../../docs/design.md), [memory provenance gap](loaded-pointer-is-scalar.md).

## Decision and rule location

The old packer excluded the enumerated void/narrow result shapes. Today's [Design KOperations, Compilation and Verification](../../docs/design.md) owns exact operation semantics, source values and stock pointer proofs; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes restoring the post-codegen substitution route. The local classification was repaired in its historical scope. Complete faithful machine-result and pointer-flow admission remains **open**; this source patch supplied no closure-complete execution evidence. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/86e274856d7ae6a9e36276154e5f0df01d6f7e8f).

## Notice it early

Inspect the producer's actual result type before following its return-register uses. Compare no-result operations, narrow scalars, pointer-sized scalars, pointers and aggregates containing either kind; distinguish a loaded numeric offset added to an independent pointer from a pointer reload. These are proposed controls based on the filter, not tests executed in that commit. [Result filter](https://github.com/eunomia-bpf/ebpfos/commit/86e274856d7ae6a9e36276154e5f0df01d6f7e8f), [independent-pointer offset lesson](loaded-offset-versus-pointer-value.md).

## Argument-free emitter result shape, 2026-10-11

The [withheld per-CPU read check/CSV](../archive/experiments/sc-static-calls/CPU-READ-STAGE-20261011.md)
initially casts an argument-free emitted result to `ExtractValueInst`; the
frozen native-record control aborts at LLVM's cast assertion. The emitter in
`plan/koperation_emitter.h` returns the direct `CallInst` when arguments are
empty, and an extract of the aggregate when arguments exist. Correcting that
shape preserves the actual result and passes the existing compiler controls.
Raw `results/sc-cpu-read-effects-20261011.tar.gz` retains the failed and
corrected sources/logs. This is a host assertion and toolchain fact, with no
pointer authority, native Linux execution or admission claim.

## A source contract needs the memory effect, not the result producer, October 15

The [pending-signal preparation/CSVs](../archive/experiments/rt-component-runtime/native-entry/pending-analysis.md) retains an original locked byte OR inside a Boolean Linux function. Early assembly lowering emits an aggregate register result with a 32-bit scalar result, but its memory footprint remains one byte. The closed-source ABI tool previously rejected that emitted instruction. It now reuses the existing decoded locked AND/OR/XOR footprint and declares only a span within one scalar BTF leaf; partial pointers, padding, unions and unknown operations refuse. The first implementation also visits an extractvalue because the result classifier intentionally follows it to its producer; require an actual call when recording the memory effect. Four focused controls preserve instruction text and reject pointer/unknown effects; ordinary source-write and global-write regressions remain separate. This declaration grants no pointer trust or lifetime and does not change the actual operation proof.

The [Source CPU-holder continuation](../../experiments/v-linking/l9/source-cpu-holders/analysis.md) retains the producer-based rule when Clang omits an extern slot's debug declaration: the complete getter body and its actual return description establish the same Native task layout before the existing typed instruction can be selected. No downstream dereference or integer width supplies authority. The existing payload-at-bit-zero descriptor marker describes encoding, not a callable contract; rejecting it blocked the matching producer despite a valid body and layout. Other codecs and genuine contracts remain unmatched. Focused controls and complete fixture-holder KVM publication/rollback pass; caller and ioctl copies remain trusted after real verifier rejections, so successful emission is not reported as their verification.
