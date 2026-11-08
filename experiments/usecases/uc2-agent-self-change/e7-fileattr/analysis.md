# E7: a coding agent changes a real metadata function

## Question

Can a real coding agent improve its file metadata workload by changing an actually reached, already verified Linux function, through the compiler, normal verifier and scoped publisher, while a peer runs unchanged?

**The path completes, and the changed JIT body is now directly observed in the selected scope. No application gain is established.** The real lsattr application is slightly slower in the median paired observation. This is a bounded use-case result, not arbitrary-change safety, a malicious-author boundary, or a stock-Linux speedup.

## Setup

A function trace in the existing KVM per-scope image records exactly 1,000 calls from workload PID71 to fileattr_fill_flags<-ext4_fileattr_get during 1,000 FS_IOC_GETFLAGS calls. The initial trace used an incorrect trailing-space filter and stopped before its workload; trace2 fixes it and exits0. The published rung1 selection receipt is experiments/measure/rungs/01-minimal/2026-11-02-001.csv. That verified row selects the target; each candidate receives its own normal load. No W repair or target-list wait is involved.

The retained AOTDEMO component-aot-fixed image is Linux7.1.8+ build#5, Oct31, with matching vmlinux/native.o/Kbuild inputs. It already supports per-cgroup versions. Its original target body is native; the published rung1 verified receipt belongs to the separate Native49/AOT cohort. The compiler profile is VERIFIER/rung1-current, driven by shared Python compiler/packager APIs. A newer retained census-unit binary supplies the source-object packaging interface. Exact paths are in config.json and raw commands. This is neither a pristine current-main kernel nor a stock-Linux baseline. “Normal verifier” means the non-trusted BPF_PROG_LOAD path of this retained eBPFOS kernel; historical support/verifier changes and native callees remain trusted.

OMP18.16.0 fleet/local-small read the real source and metadata-audit goal, investigated flag definitions, and wrote the C proposal and explanation. The actual native session is 01a1a81e-b8b4-706d-b6ec-14b61f6ab368. The observed gateway base is the internal llm-gateway service; this session does not establish a public HTTPS gateway request or a particular backend model. No harmful code was requested. The agent runs on the Workspace control plane and proposes for a guest tenant; the model process's host kernel is not modified.

The proposal replaces eight conditional updates of file_kattr.fsx_xflags with masked shifts and one store, preserving the other fields and flag mapping. The agent initially inverted its added BUILD_BUG_ON; the existing compiler refused that written draft with dontcall-error, and the agent corrected it. That is a compiler catch, not a verifier diagnosis of a memory or logic defect. The operator then prohibited added checks: the assertion was removed from the final proposal. E7 does not import, call, build or run top-level verifier/, including the effects checker. Historical effects refusals remain historical. A conditional-mask scratch draft and a assistant branch-hint diagnostic were not published or credited with gains. proposals.csv distinguishes all of them.

The cgroup A source-submit process sends the exact committed proposal through the existing serial artifact transport. The configured C frontend, shared compile_source/census preparation and normal-only exporter prepare it. image-link loads the same object and publishes it with --cgroup A. A verified cgroup rule selects the version. BPF_LINK_UPDATE alternates original/selected predicates, and closing the owner restores the original. No trusted retry receives verification credit. No compiler, verifier or runtime admission rule was added.

A and long-lived peer B share 64 ext4 files and inherited open file descriptions. Half the files have NODUMP and 42 of64 have NOATIME; ordinary extent flags remain. Both run real e2fsprogs lsattr -R plus GETFLAGS/FSGETXATTR scans. Both work during compilation/loading. Complete lsattr outputs and metadata are compared with original observations by userspace experiment oracles, not production admission checks.

The completed run is results/uc2/e7-workload/gdb-witness-02/. Existing run.py, workload.c and proposal.c were committed before execution; observer commits are 93554c0ba8 and 9e6768ef61. Reproduce with:

```sh
python3 -u experiments/usecases/uc2-agent-self-change/e7-fileattr/run.py --witness --run <fresh-run-name>
```

Read free -g before starting a guest; this run had21GiB available. Guest memory was2GiB. No whole-image measurement was run.

## Execution observation

After normal admission and publication, the existing experiment adapter uses QEMU8.2.2's native GDB remote protocol and hardware execution breakpoint. Live program metadata identifies the exact fileattr_fill_flags BTF function in program10. Publisher fd75 independently reports prog_id10, prog_jited1 and verified_insns33. The publisher reports1verified/0trusted, and the live JIT metadata reports211total JIT bytes across2functions. The target body is98bytes at0xffffffffa000014c.

The observer arms that entry on each phase, records the raw stop/RIP/bytes, removes it after the first hit or completed audit, and detaches before timings. B is parked outside its own diagnostic audit; A blocks while B audits. Participant attribution comes from these controlled phases, not the QEMU thread tag (a vCPU identity, not a Linux PID).

| Controlled real lsattr audit | A rule | Stop | RIP at candidate entry | Output errors |
|---|---:|---|---:|---:|
| A, phase1 | selected | T05 trap | yes |0|
| B, phase2 | selected | T02 manual stop after completed audit | no |0|
| A, phase3 | original | T02 manual stop after completed audit | no |0|
| A, phase4 | selected | T05 trap | yes |0|

Both selected traps stop exactly at the BTF-resolved candidate entry with bytes f30f1efa0f1f4400000f1f00554889e5. The no-hit observations bound one complete64-file audit each; they do not prove universal noninterference or count all calls. witness.csv is the small extract; witness.json, live-programs.csv and publisher-fdinfo.txt retain raw correlation. Debugger detach returned OK. The subsequent timing matrix has nine alternating-order pairs,20complete audits and262,144ioctls per cell, with no debugger breakpoints attached.

The first observer run, gdb-witness-01, had traps but inconsistent recorded RIP and earns no execution-witness credit. QEMU's single-register handler reads cached KVM state, while its all-register handler synchronizes it. The forward observer repair requests g before p10 and retains both raw replies. The affected matrix was rerun completely. This changes host experiment observation only, not admission or kernel execution rules. See the upstream [QEMU handlers](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/gdbstub/gdbstub.c) and [x86-64 register description](https://raw.githubusercontent.com/qemu/qemu/v8.2.2/gdb-xml/i386-64bit.xml).

## Results

| Observation, gdb-witness-02 | Result |
|---|---:|
| Normal verifier return code |0|
| Publisher counts |1verified,0trusted,0native,0pipeline bugs|
| Publication / restoration |1entry /1entry|
| Controller / launch result |0 /0|
| Candidate JIT size / target body size |211 /98bytes|
| Publisher fdinfo verified_insns field |33|
| Real application median paired selected/original time |1.026054|
| Real application original / selected median per20audits |25.731 /26.422ms|
| Faster selected application pairs |2of9|
| Ioctl-loop median paired selected/original time |0.971483|
| Ioctl-loop original / selected median per262,144calls |26.446 /26.042ms|
| Faster selected ioctl pairs |6of9|
| Selected work during admission |23,806batches|
| Peer checked ioctls, all phases |47,036,416|
| Peer selected-phase-labeled ioctls |694,272|
| Peer regular application audits |22,967|
| Additional controlled B audit |1|
| Observed selected / peer output errors |0 /0|
| Timed application audits |360|

Each admission-time batch contains1,024GETFLAGS,1,024FSGETXATTR and1lsattr audit. Peer phase labels are sampled before an entire scanner/application batch, which can straddle a rule update;694,272 is not exact wholly-selected exposure. The controlled peer pause is not a peer-latency result. No peer p50/p99 or E8 churn result is claimed.

| Latency, gdb-witness-02 | Observation |
|---|---:|
| Host C compile and packaging |35.189s|
| Source submission -> first selected metadata result |39.582s|
| Publication owner launch -> ready |46.936ms|
| Publication owner launch -> first metadata result |47.136ms|
| Median of18BPF_LINK_UPDATE calls |61.0815us|
| Rollback release -> owner exit |0.841ms|

Proposal-to-active includes source transport, compilation, packaging, initial normal load, delivery and live publication through the first result. It excludes model generation, image/tool preparation, boot and initial oracle setup. Publication includes launch and live load/link. Rollback includes detach/retirement and owner wait. After detach A checks65,536metadata calls and one full lsattr audit; B completes7more regular scanner/application batches. working_during_admission_batches in times.csv is a count, not nanoseconds.

The earlier completed mask-normal-03 application ratio was1.286217 and loop ratio0.889210. Host timing varies widely; neither that run nor this rerun establishes gain. Its235original/211candidate observations were previously mislabeled as BPF instruction counts: image_link.c prints jited_prog_len, so they are JIT byte lengths. That label is corrected in results.csv and the historical review. No source-only instruction reduction claim follows.

## Failed and excluded work

Mask-normal-01 stopped before verification because an outer assertion-removal edit truncated the unrelated Linux translation-unit tail. That forward-fixed editing failure is not a naturally bad model proposal. Mask-normal-02 normally verified and published, then optional fentry measurement faulted the retained guest in __arch_prepare_bpf_trampoline. That probe was removed rather than repaired with a new guard. Sparse sampling and unavailable in-guest hardware-breakpoint diagnostics earn no witness credit.

A continuation coding request for vm_stat_account returned no C definition before its child was aborted. Its prompt's per-copied-VMA/frequency claims were unsupported: dup_mmap copies counters directly and uses the helper for VM_DONTCOPY subtraction. It earns no proposal, traced-workload or admission credit. Its unused static ranking helper was discarded. The completed observation reuses the actual model-written metadata proposal.

## Limits

Normal verification establishes only what this retained verifier and modeled call contracts enforce. It does not prove flag-translation semantics, shared algorithm invariants, locking or lifetime rules outside those contracts, or protection from malice. Effects refusal is absent. No new unsafe proposal or negative fixture was authored, and no model-origin memory/locking/lifetime defect was diagnosed here. No defect-catching rate is claimed.

Entry traps establish bounded changed-body engagement, not complete path coverage or all-input correctness. Equal observed outputs are a functional workload observation. Privileged compiler/publisher control, historical support code and native callees remain trusted. The retained linker emits malformed JSON scope_record with newer packaging metadata; raw loaded/linked/restored output, fdinfo and host records carry lifecycle evidence.

The comparison changes execution form from native original to BPF candidate. It cannot isolate a source-only optimization. The application includes fork/exec and traversal. These are one-boot paired observations on a shared host, not quiet-machine performance conclusions. There is no matched stock-Linux comparison. Existing file flags change data rather than this conversion implementation; no sched_ext/struct_ops hook exists for it, but this alone establishes no superiority over stock knobs.

Rollback was an intentional lifecycle operation, not recovery from a naturally occurring admitted application regression. The current experiment therefore supplies no time to first gain, amortization or regression-recovery success.

## Conclusion

A real agent's nonconstant C change passes normal verification, is published for its workload scope, and is directly observed at its JIT entry in selected audits. The peer and original-rule controlled audits do not enter that candidate; tested application outputs remain unchanged, including after rollback. The use-case path works without W repairs or effects checks. The intended application improvement remains unestablished. The next use-case step is a more consequential workload-reached change, rather than more write-authority repair.

## Current persistent-tree entry

The current runner requires --tree and uses that configuration's Native build,
compiler, generated unit make rules, provider units, SDK and compiled image.
It no longer reads the archived AOTDEMO, VERIFIER, IMAGE or uc2 input folders.
The retained historical config above still describes its original result;
current artifact paths are discovered from the supplied tree.

For preparation on the minimal kernel configuration, submit the existing
run.py with --tree TREE --run current-preparation --prepare-only under
flock TREE/.lock. The incremental runtime/measure/Makefile builds the unchanged
scanner/controller and a reusable ext4 data fixture. Source packaging uses
runtime.link.source_proposal. A preparation result is not guest admission,
lsattr timing or scoped execution. The full existing workload uses the
filesystem-capable configuration's compiled image, matching producer CPU
defaults, and its normal source-load and scoped publisher. The shared files,
peer, audit counts, output oracles and timing windows remain unchanged.

Preparation job 79 stopped while building the scanner: the SDK's installed
UAPI tree omits linux/bpf_kernel_rule.h. The scanner build now also reads the
existing producer source's include/uapi directory, after the SDK headers, so
this project extension comes from the same configured kernel. No header copy,
SDK fork or host installation is introduced. The guest workload has not run.

Job 81 reached the raw UAPI headers but stopped on their intentional userspace
warning. The original scanner recipe used kernel/tools/include/uapi before
kernel/include/uapi. That ordering is retained after the SDK directory, so
ordinary userspace types come from the producer's tools headers and the
project-only extension still comes from its UAPI source. No warning is
suppressed and no compiler policy is changed.

Job 84 at main 84662f3393 completed current preparation on kernel 12ee885372:
the scanner and reusable ext4 fixture built, fileattr_fill_flags compiled and
packaged, and compilation/package time was 2.437 seconds. Raw preparation is
TREE/raw/e7/current-preparation-20261108/preparation.json. This is not a guest
admission, filesystem workload, scoped-execution or application-gain result.
