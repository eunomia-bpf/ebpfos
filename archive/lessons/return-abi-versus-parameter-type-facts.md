# Packing only the return value discarded unchanged parameter descriptions

A whole-function ABI comparison can lose valid argument facts when lowering changes only the return representation. Argument and result contracts must each be tied to the actual source and physical ABI.

## What happened

On 2026-10-06, 7895b485 located native parameter facts lost after result/status packing in __get_file_rcu, __page_cache_release and perf_event_mmap. The C++ rule checked actual symbol/debug owner, argument count, physical argument ABI and source parameter graph independently; return facts still required the full native signature. Sixty-five target pairs had identical executable sections and no changed verdict. Fresh stock KVM loads remained 790/22; unchanged providers supplied 21 clean composed functions, zero gain. Raw: results/v-defined-args-6531-20261006.tar.gz. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Root cause

The October 10 [integer-result rule/CSV](../../experiments/v-verifier/INTEGER-RESULT-ABI-20261010.md)
exposed the same coupling in split-record parameter recovery. The first
`integer_combine` control retained an unsupported six-input aggregate ABI
because the parameter matcher accepted only scalar results. An independently
validated, exact integer aggregate result now permits that parameter mapping;
the result itself lowers separately to caller-owned storage. The final
4,096 native/eBPF KVM pairs match both returned words and state effects.
The production extractor also preserves the aggregate callee description
before separate unit lowering. The host LLVM-extract diagnostic discarded
it and rejected a compatible link; the production-extractor control links
compatible units and rejects two incompatible layouts. Raw failures and
final evidence are retained in `results/v-integer-results-20261010.tar.gz`.
When arguments are also split, extraction must project their physical
prototype before installing the result's preserved source signature; the
final separate-unit control covers both changes together.

The whole definition-parameter report identifies a return-only change invalidating whole-signature matching. Inference: one failed aggregate comparison discarded independently valid argument evidence. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Options and trade-offs

Independent parameter validation retains real facts at compiler-analysis cost, while checking result facts separately prevents treating a status aggregate as a native pointer. Guessing parameters from names alone can accept changed layouts or ABIs. Keeping everything unknown is conservative but loses source descriptions. These facts still do not supply trust, lifetime or writes; the distinction fits today's typed compiled calls under stock checks. No performance or admission gain was measured. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Decision and rule location

The shared C++ analysis retained matching definition arguments across return packing and kept return checks strict. [Design Compilation and typed exports](../../docs/design.md) and [BPF call ABI](bpf-call-abi.md) own actual lowered contracts. The description loss was fixed; complete source access/call admission remains **open**. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Notice it early

Change only a return representation in a fixture, then separately change argument width/count/layout. Inspect late parameter facts and keep result-contract validation independent. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

The [fourth cached-entry intake/readback](../../experiments/wk-whole-kernel/ready-entry-round4/result-contract-readback.csv) retains `umount_check` as argument-compatible with a prepared32-bit result,yet allfour actual entry loads refuse `replacement requires a scalar or void result` at0 processed instructions. The preserved compatibility and entry-site metadata do not establish the separate replacement-result contract. Attribute this to P/RT's entry ABI,with the root **not checked**,rather than a rejected own body. A host parser control covers the exact saved stop;no native ABI or verifier rule is weakened.


The October19 [whole erased-result class/CSVs](../../experiments/p-asm-files/erased-returns-20261019/analysis.md) finds seven saved void LLVM definitions whose original C returns an integer. A retained logical prototype cannot recreate a computation removed by IPO. Replaying their five actual configured C translation units through the existing requested-root retention restores all seven return computations before extraction. Both arms still compile6/admit1;only __file_ref_put_badval advances native entry preparation and newly links. Four existing call-permission failures,an unavailable hrtimer binding and the scheduler source-layout/native-alias stop remain explicit. The family control now requires an ignored-return caller to lose its result without retention and retain the real XOR/result with named-root retention,across O2/Os and LTO.48 retention controls pass;the shared source-order control also preserves mandatory source-control before import and import before pointer-use checking. Five entry-byte checks and six equal workload windows establish linking/stability,not individual execution:sampled calls remain0.
