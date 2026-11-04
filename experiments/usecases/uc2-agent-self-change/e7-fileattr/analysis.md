# E7: a coding agent changes a real metadata function

## Question

Can a real coding agent improve its file metadata workload by changing an actually reached, already verified Linux function, through the compiler, normal verifier and scoped publisher, while a peer runs unchanged?

**The compiler/normal-load/publication/workload/rollback path completed. No application gain is established.** The real lsattr application is slower in the median paired observation. This is a bounded use-case result, not a claim that arbitrary kernel changes are safe, a malicious-author boundary, or a stock-Linux speedup.

## Setup

A function trace in the existing KVM per-scope image records exactly1,000 calls from workload PID71 to fileattr_fill_flags<-ext4_fileattr_get during1,000 FS_IOC_GETFLAGS calls. The first trace attempt used an incorrect trailing-space filter and stopped before its workload; trace2 fixes the filter and exits0. The published selection receipt is experiments/measure/rungs/01-minimal/2026-11-02-001.csv: this function compiled, ran as eBPF and verified. No25-target wait or W repair is involved.

The retained AOTDEMO component-aot-fixed image is Linux7.1.8+ build#5, Oct31, with its matching vmlinux/native.o/Kbuild configuration. It already supports per-cgroup versions. The selected function's original body in this older image is native; its published rung1 receipt is from the separate Native49/AOT cohort and selects the target, not a claim about this image. The compiler profile is VERIFIER/rung1-current; current shared Python compiler/packager APIs drive it. A newer existing census-unit binary supplies the current source-object packaging interface; the old profile binary stopped at its obsolete command interface. These exact paths are in config.json/raw command records. These are retained compiler/image identities, not a pristine current-main kernel or a stock-Linux baseline. The normal verifier is the non-trusted BPF_PROG_LOAD path in this eBPFOS kernel; historical support/verifier changes and native callees remain in the trusted computing base.

OMP18.16.0 fleet/local-small read the real source and the metadata-audit goal, investigated the actual flag definitions, wrote a C proposal and explanation, and ran its own arithmetic diagnostics. Its native fleet model ID is local-small, provider fleet. The observed mounted gateway base URL is the internal llm-gateway service; this E7 session did not establish a request to the public HTTPS endpoint. The raw session ID is01a1a81e-b8b4-706d-b6ec-14b61f6ab368. No model was asked for harmful code. The agent runs on the Workspace control plane and proposes for a guest workload tenant; this does not modify the model process's host kernel.

The candidate optimization replaces eight conditional updates of file_kattr.fsx_xflags with masked shifts and one store, preserving the other fields and the current flag mapping. The agent initially inverted its added BUILD_BUG_ON; the existing compiler refused that written draft with dontcall-error, and the agent corrected it itself. That is a compiler catch, not a verifier diagnosis of a memory/logic defect. The operator subsequently prohibited added checks and removed effects refusal: the added assertion was removed from the final proposal, and E7 no longer imports, calls, builds or runs verifier/. The ordinary Linux assertions in unrelated original functions remain unchanged. Old effects refusals are historical data only. A conditional-mask scratch draft and a assistant branch-hint diagnostic were not published or credited with gains.

The guest source-submit process in cgroup A emits the exact committed proposal over the existing serial-artifact mechanism. The host uses the saved configured C frontend, shared compile_source/census preparation and normal-only exporter. The same object is subsequently loaded by image-link with --cgroup A; a verified cgroup rule selects it. BPF_LINK_UPDATE alternates original/selected predicates and closing the owner restores the original. No trusted retry is counted. No compiler/verifier/runtime admission rule or product wrapper was added.

A and a long-lived B peer share64ext4files and inherited open file descriptions. Half the files have NODUMP and 42 of 64 have NOATIME; ordinary extent flags remain. Both run real e2fsprogs lsattr -R and GETFLAGS/FSGETXATTR scans. Both keep working while source compilation/loading takes place. The workload compares complete lsattr output and metadata with its original observations. These are userspace experiment oracles, not production admission checks. The timing matrix has nine alternating-order pairs,20complete64-file application audits and262,144ioctls per cell, inside one boot. Tracing is absent during these timings.

Code was committed before the new-policy runs: ba2276f821,2520d027ae and489e8ee0ad. The final raw run is results/uc2/e7-workload/mask-normal-03/. The single experiment adapter is run.py; earlier ad-hoc drivers were retired rather than retained under scratch/input paths.

## Results

| Observation | Result |
|---|---:|
| Candidate actual normal loads | Pass; initial load5 and publisher load10 |
| Publisher counts |1verified,0trusted,0native,0pipeline bugs |
| Compiled program instructions, original control -> candidate |235 ->211 |
| Publication / restoration |1entry /1entry |
| Controller / launch result |0 /0 |
| Real application median paired selected/original time |1.286217 |
| Real application original / selected median per20audits |54.861 /61.916ms |
| Ioctl-loop median paired selected/original time |0.889210 |
| Ioctl-loop original / selected median per262,144calls |42.474 /41.367ms |
| Selected-process work during admission |6,147batches, each2,048checked ioctls plus1lsattr audit |
| Peer checks, all phases / selected-phase label |13,791,232 /626,688ioctls |
| Peer complete application audits |6,734 |
| Observed selected / peer output errors |0 /0 |
| Timed application audits |360 |

The application has three faster selected pairs of nine and is slower in the median paired observation. The loop has seven faster selected pairs of nine. Neither the lower instruction count nor the loop ratio proves an application benefit. Pair ratios and ratios of medians differ; the table explicitly labels them. The original and selected times move widely on this shared host. No time to first gain or amortization claim is available.

| Latency | Observation |
|---|---:|
| C compile and packaging on host |24.917s |
| Source submission -> first active metadata result |44.466s |
| Publication owner launch -> ready |55.760ms |
| Publication owner launch -> first metadata result |55.970ms |
| Median of18 BPF_LINK_UPDATE calls |56.621us |
| Rollback release -> owner exit |10.326ms |

Proposal-to-active includes source transport, compilation, packaging, initial normal load, object delivery and live publication through the first observed result. It excludes coding-agent generation, image/tool preparation, boot and initial file/oracle setup. Publication includes process launch and live load/link; rollback includes detach/retirement and owner wait. The restored selected process then checks65,536metadata calls; the peer completes three additional application/scanner batches in the restored phase. The selected process does not rerun a complete lsattr audit after detach, so its post-detach observation is the scanner. The working_during_admission_batches row in times.csv is a count, not nanoseconds.

The normal-only mask-normal-01 attempt stopped before verification because the outer agent's assertion-removal edit truncated the unrelated Linux translation-unit tail. That edit was repaired in a forward commit; it is not a naturally bad model proposal. Mask-normal-02 compiled and normally verified the final body and published it, then the optional fentry measurement hit a guest page fault in __arch_prepare_bpf_trampoline via arch_bpf_trampoline_size. This was removed, not repaired by adding a check; it does not diagnose the model proposal as defective. Earlier software/PMU sampling had too few samples for an execution witness, and kernel hardware breakpoints were unavailable in this image. Those diagnostics earn no gain or admission credit.

## Limits

Normal verification establishes only what this retained verifier and its modeled call contracts enforce. It does not establish the correctness of the flag translation, shared algorithm invariants, locking, lifetime rules outside those contracts, or protection against malice. Effects refusal is not on the current path. No new unsafe proposal or negative fixture was authored.

The final run has actual normal-loader and publisher/restoration receipts and a traced workload target, but no independent changed-body execution counter: the optional tracing mechanism is unavailable. Equal outputs alone cannot prove that the changed body ran. Accordingly these paired observations are reported as selected-rule versus original-rule timings, not proof of a verified-body speedup. The retained linker also emits a malformed JSON scope_record with newer preparation metadata; its loaded/linked/restored stdout and the normal export/host records carry the reported lifecycle observations, rather than treating that file as valid JSON.

The baseline is the unchanged body on the same support image, not stock Linux. Existing file-attribute knobs change data and cannot replace this conversion implementation; no sched_ext/struct_ops hook exists for it. This run supplies no tuned-stock comparison or stock superiority result. Peer preservation is bounded to these read-only metadata audits on shared files, not a universal noninterference proof. Privileged source/publisher control and the rest of the staged image remain trusted. No model-origin locking/lifetime bug was refused or diagnosed here, and no defect-catching rate is claimed.

## Conclusion

A real agent's nonconstant C optimization reaches normal verification and scoped publication today, without waiting for the earlier target list or another write-authority repair. The normal-only workload path completes with zero tested output errors and rollback. It does not establish the intended real application gain; the application median paired time is worse, and direct changed-body execution evidence remains unavailable. The next use-case decision is to choose a more consequential workload-reached function and improve execution evidence using an already working observation path, rather than resume W or add an admission check.

Peer phase labels are sampled before a whole scanner/application batch. A batch may straddle a rule update. The626,688 figure is therefore phase-labeled selected work, not an exact count of calls wholly inside a selected-rule interval. The raw zero-error total is unchanged.

The primary comparison also changes execution form, from this image's native original to the BPF candidate, and the application includes fork/exec and file traversal. It cannot isolate a source-only optimization benefit.
