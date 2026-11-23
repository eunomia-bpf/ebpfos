# Upstream preparation after the identity-path repair

Question: what composes after retaining external source prototypes and restoring the two promoted source names?

Setup: same frozen image headers, same 692-component discovery, same widened upstream pool and retained baseline as 2075. Job 2173 reuses the baseline and retained directory, archives previous metadata/logs first, and reruns the candidate producer. Exact source changes and release selection remain in the retained directory. The compressed preparation record includes selection, all failure records and before/after disk space. Reader 2187 produces the small tables here.

| Subsystem/version | Source inputs | Entry objects | Producer-failed components | Observation |
|---|---:|---:|---:|---|
| ext4 image baseline | 843 selected | 840 | 2 | Retained baseline |
| ext4 upstream 2075 | 841 emitted / 843 | 447 | 257 | Historical faulty candidate path |
| ext4 upstream 2173 | 843 emitted / 843 | 660 | 74 | Repaired metadata and source names |
| virtio-net image baseline | 115 selected | 101 | unrecorded aggregate | Retained baseline |
| virtio-net upstream 2027 | 115 emitted / 115 | unrecorded aggregate | unrecorded aggregate | Aborted at mutex_lock mismatch |

The virtio candidate abort does not establish zero candidate outputs or one aggregate failure. Its old source mismatch is consistent with the external-prototype tool defect exposed by the ext4 identity control; a repaired rerun is required. ext4 classes.csv lists all 74 current failures. Same-source control 2166 also has 74 failures, so these remain candidate-path correctness issues, not established release incompatibilities. The additional private-literal namespace repair was built after 2173 and has not yet been qualified on the full control.

Application attempts 2185/2186 submit the baseline/candidate partial packages to AOT while preparing the unchanged compilation and three-service workload. Large versions load into an empty cgroup before application warmup, followed by task-binding activation under load. Both fail before the intended publication/application result: baseline loader 137, candidate loader 1. Recorded imports include missing BTF for __ebpfos_percpu_coordinate.cpu_fbatches/hrtimer_bases; the candidate also has real BPF_PROG_LOAD -524 outcomes. Their complete raw data stay under raw/usecase-applications/20261123-ext4-{baseline,candidate}-applications. These are attempted partial-package loads, not whole-ext4 replacement, successful application switching or throughput results. The small-package controller qualification 2179 successfully builds, activates 17 tasks and restores its rule; it does not qualify these larger packages.

Disk estimate before 2173 is 30 GiB additional, based on prior ext4/loop products with baseline reuse. Volume free bytes are 89,284,853,760 before and 73,068,949,504 after, approximately 16.22 GB consumed concurrently. The volume stays below 90% use. Component C frontends are the requested changed-component production; worker CC/LD/AR-labelled lines and image builds remain zero.

Conclusion: the repaired path adds 213 prepared entry objects and closes both input-name holes. Remaining identity failures and actual load failures bound whole-component application claims.
