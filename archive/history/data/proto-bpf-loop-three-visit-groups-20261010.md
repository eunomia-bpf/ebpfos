# proto-bpf-loop-three-visit-groups-20261010

Raw: `results/proto-bpf-loop-three-visit-groups-20261010`. Date, storage and raw availability: [inventory](INDEX.md).

The earlier preparation snapshot is now followed by completed KVM output for paired versus three-visit explicit-pointer countdown groups at bounds 34, 35 and 36 under `-fno-strict-overflow`. Saved inputs retain first-position remainder handling, captured wide counts, branch dispatch and forward/backward/alternating/random command patterns. The KVM guest is Linux `7.1.8 #10`, built October 6.

The admission CSV shows paired controls admitting at 34/35 and exhausting stock processed work at 36. Every three-visit variant rejects earlier on a map-value bounds check for the third byte load. The smaller processed-work totals reflect earlier failure, not a verification improvement. Successful paired entries have BPF/oracle comparisons; rejected three-visit entries have separate native checks only, with no executed BPF or JIT size inferred. Diagnostics preserve generated-code and verifier-tail observations and the completed execution scope.

The source/natively checked three-visit behavior does not prove that the verifier can maintain its address relation. These bounded results establish no generic Linux rewrite, WK admission gain, timing measurement or whole-kernel result. The preparation extract remains linked alongside the completed output; no experiment was repeated by this workstream.

CSV extracts: [proto-bpf-loop-three-visit-groups-20261010.001.csv](proto-bpf-loop-three-visit-groups-20261010.001.csv), [proto-bpf-loop-three-visit-groups-20261010.admission.csv](proto-bpf-loop-three-visit-groups-20261010.admission.csv), [proto-bpf-loop-three-visit-groups-20261010.diagnostics.csv](proto-bpf-loop-three-visit-groups-20261010.diagnostics.csv), [admission.csv](../../../experiments/proto/archive/loops/bpf-loop-three-visit-groups/admission.csv).

Reader inspection version: 9.
Table format revision: 2.
