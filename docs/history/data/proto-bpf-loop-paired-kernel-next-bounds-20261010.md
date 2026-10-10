# proto-bpf-loop-paired-kernel-next-bounds-20261010

Raw: `results/proto-bpf-loop-paired-kernel-next-bounds-20261010`. Storage, date and availability: [inventory](INDEX.md).

This bounded fixture compares signed 64-bit unmasked command ordinals with explicit byte pointers for odd-first paired countdown visits at bounds 34, 35 and 36. Both entry forms use `-fno-strict-overflow`, a captured count masked by 255, branch dispatch and shared recurrence bodies. Saved parameters cover forward, backward, alternating and random command walks, zero and active recurrence counts, and dominant targets. The separate native entries and admitted BPF entries were compared with a single-step oracle in the saved KVM run on `Linux 7.1.8 #10`, built October 6.

The [admission CSV](proto-bpf-loop-paired-kernel-next-bounds-20261010.admission.csv) shows both representations admitting at 34 and 35 and both rejecting at 36 with `-E2BIG`: processed verification work reaches the unchanged stock limit. Successful returns retain a stale errno field; rc and verifier outcome determine admission. Pointer entries reduce generated text and processed work slightly without moving this boundary. The original extract preserves oracle comparisons, generated-code summaries, verifier statistics and scope. Rejected entries have native comparisons only; no BPF execution or JIT size is inferred for them.

The result holds for these saved fixtures and compiler flags. It supplies no Linux-function or WK admission credit, whole-kernel result, timing measurement, intermediate-write proof or concurrent/fault semantics. Current compiler behavior would require a new run.

CSV extracts: [proto-bpf-loop-paired-kernel-next-bounds-20261010.001.csv](proto-bpf-loop-paired-kernel-next-bounds-20261010.001.csv), [proto-bpf-loop-paired-kernel-next-bounds-20261010.admission.csv](proto-bpf-loop-paired-kernel-next-bounds-20261010.admission.csv).

Reader inspection version: 9.
Table format revision: 2.
