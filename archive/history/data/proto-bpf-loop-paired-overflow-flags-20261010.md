# proto-bpf-loop-paired-overflow-flags-20261010

Recorded from `results/proto-bpf-loop-paired-overflow-flags-20261010`; date 2026-10-10; workstream PROTO. Storage, age and current raw availability are in the [inventory](INDEX.md).

The completed stock KVM fixture compares default entry compilation with `-fno-strict-overflow` for signed 32-bit command ordinals. Both use captured 64-bit counts, odd-first paired countdown visits, unmasked ordinal addressing and bounds 31/32/33. The saved result reports successful admission and matching untimed native/BPF oracle checks for all variants. The linked extract shows their actual verifier work and generated-code measurements; the guest identifies Linux 7.1.8 #10. This is bounded fixture evidence, with no Linux-function or WK admission credit, whole-kernel execution, or general overflow/equivalence proof. The saved result supersedes the experiment README's preparation-time pending result.

CSV extracts: [proto-bpf-loop-paired-overflow-flags-20261010.001.csv](proto-bpf-loop-paired-overflow-flags-20261010.001.csv). The extracts retain saved diagnostics and key data; repeated log lines are not independent experiments. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
