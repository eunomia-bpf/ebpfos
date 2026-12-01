# An error-valued map BTF record crashed publication

A non-NULL kernel metadata pointer can encode an error instead of an allocated record. Dereferencing it while selecting a result channel crashed publication of an otherwise stock-admitted program containing an unrelated scalar map.

## What happened

On 2026-10-05 [kernel 4bce8dbbb](https://github.com/eunomia-bpf/ebpfos-linux/commit/4bce8dbbba5c37543c062673c4881aa7a3d56a5a) changed the channel selector from `!map->record` to `IS_ERR_OR_NULL(map->record)` before accessing `record->cnt`. The whole S report identifies a legitimate eight-byte scalar map whose stock field record was `ERR_PTR(-EINVAL)`. Adding it to a stock-admitted pointer entry produced a publication oops in four-vCPU KVM. Raw `results/s-result-channel-fault-20261005/before/` retains that failure; `publication-only/` passed publication and exposed a separate zero-fault result bug, now recorded in [entry rejection status](entry-rejection-status.md). Final `after/` and `evidence/`, Linux 7.1.8 #69 / LLVM 18.1.3, retain 42 positive fixture loads, five expected stock rejections and lifecycle/ownership checks. Stock verifier source was unchanged, archived signature models stayed 976/1,031 and BusyBox running gain was zero. [Whole S report at the retained snapshot](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Root cause

The source patch directly shows a NULL-only guard followed by a field dereference. Linux error pointers are non-NULL; this record was not a valid allocation. Inference: the selector assumed that every map with the required size and nonzero record had usable kptr metadata, although an ordinary scalar map could satisfy those outer shape tests. [Whole S report at the retained snapshot](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Options and trade-offs

Checking NULL alone is small and crashes on the observed legal scalar-map case. Rejecting any object containing such a map would avoid the dereference but unnecessarily exclude unrelated state. Skipping error/absent records during channel discovery preserves those maps at negligible metadata-scan effort; a candidate channel still needs the exact field/type/ownership contract. Silently accepting a wrong channel during execution is a separate semantic failure, not a substitute for that contract. These checks repair native metadata consumption without changing what the stock verifier accepts. Today's compiled components must preserve source state and use actual valid loader/kernel metadata; no native result-channel executor is retained. This correctness repair measured no performance gain. [Whole S report at the retained snapshot](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Decision and rule location

The historical scanner ignored invalid field records before dereferencing them, then validated real channel candidates. The native route is retired under [Design Not part of the design](../../docs/design.md). [Design Loading and linking and Safety](../../docs/design.md) owns compatible compiled state and safe publication; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the stock-verifier invariant. The observed metadata crash was fixed; no present recurrence is established by this historical review. [Whole S report at the retained snapshot](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Notice it early

Include an unrelated same-sized scalar map beside the real channel. Distinguish absent, error-valued and allocated records before reading fields, and test publication separately from stock loading and invocation. A successful verifier load cannot establish the safety of later kernel metadata traversal. [Whole S report at the retained snapshot](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

## Sized-buffer recurrence, 2026-10-12

[Sized-buffer controls/CSV](../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) records a real KVM oops from dereferencing `btf_find_decl_tag_value`’s absent-tag `ERR_PTR(-ENOENT)`. The corrected parser treats absence as no promise and rejects duplicate/malformed tags. Final 29 load controls and 8,192 differential pairs pass; the failed guest remains in `results/v-buffer-contract-20261012/evidence.tar.gz`.
