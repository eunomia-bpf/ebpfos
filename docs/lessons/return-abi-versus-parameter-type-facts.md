# Packing only the return value discarded unchanged parameter descriptions

A whole-function ABI comparison can lose valid argument facts when lowering changes only the return representation. Argument and result contracts must each be tied to the actual source and physical ABI.

## What happened

On 2026-10-06, 7895b485 located native parameter facts lost after result/status packing in __get_file_rcu, __page_cache_release and perf_event_mmap. The C++ rule checked actual symbol/debug owner, argument count, physical argument ABI and source parameter graph independently; return facts still required the full native signature. Sixty-five target pairs had identical executable sections and no changed verdict. Fresh stock KVM loads remained 790/22; unchanged providers supplied 21 clean composed functions, zero gain. Raw: results/v-defined-args-6531-20261006.tar.gz. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Root cause

The whole definition-parameter report identifies a return-only change invalidating whole-signature matching. Inference: one failed aggregate comparison discarded independently valid argument evidence. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Options and trade-offs

Independent parameter validation retains real facts at compiler-analysis cost, while checking result facts separately prevents treating a status aggregate as a native pointer. Guessing parameters from names alone can accept changed layouts or ABIs. Keeping everything unknown is conservative but loses source descriptions. These facts still do not supply trust, lifetime or writes; the distinction fits today's typed compiled calls under stock checks. No performance or admission gain was measured. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Decision and rule location

The shared C++ analysis retained matching definition arguments across return packing and kept return checks strict. [Design Compilation and typed exports](../design.md) and [BPF call ABI](bpf-call-abi.md) own actual lowered contracts. The description loss was fixed; complete source access/call admission remains **open**. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).

## Notice it early

Change only a return representation in a fixture, then separately change argument width/count/layout. Inspect late parameter facts and keep result-contract validation independent. [Whole definition-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/f630da71/experiments/v-verifier/BTF-DEFINITION-PARAMETERS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/7895b485).
