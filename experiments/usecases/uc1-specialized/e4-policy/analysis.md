# E4: verified process-scoped sparse readahead

## Question and answer

Does a different kernel policy for one process's file improve a real cold strided workload against stock Linux, while another process reads an unselected file?

**Yes for the selected fio workload, with a neighbour tradeoff and large timing spread.** Median per-boot paired elapsed is0.296664 times stock with readahead disabled, faster in5/5pairs. Against stock default it is0.269461, faster in4/5pairs; one pair reverses to1.310979. The peer is not latency-unaffected: its median paired ratio against stock readahead-zero is1.146537, slower in3/5pairs. There is no material I/O-count reduction.

This is a handwritten policy compiled and normally verified for an ordinary Linux function. It is E4, not E2 automatic specialization. The image is support-native except for the published BPF policy; it is not a whole-AOT-versus-stock result. Per-file specialization itself is not claimed as new.

## Setup

Run fio3.36 with sync buffered4KiB reads, skipping60KiB after each read, through an allocated256MiB ext4 file. Each cell transfers16MiB through a long-lived descriptor. A second fio process concurrently performs seeded random4KiB reads of16MiB from a different guest device. Both read-only virtio devices use the same immutable raw ext4 image containing nonzero0x5a data. Host cache=none; only guest page-cache coldness is claimed. Each cell starts after drop_caches. The random peer is cgroup B; the selected file's process is cgroup A.

Stock is unmodified Linux7.1.8 O2 full LTO with Clang/LLD18. Support uses the same ordinary configuration plus EBPFOS/PTVIEW and its native producer. The complete generated diff is kernel-config.diff: BPF_STACK_SHIFT13 and EBPFOS_BUILD/KOPERATION/ENTRY_LINK/PTVIEW/AUTOBIND; PLT is off. Both use4vCPUs,2GiB RAM, host CPU and the same QEMU/storage settings. This is one shared host, not a quiet final timing window.

policy.c replaces page_cache_sync_ra with eight sparse requests at page indices index+16*j, calling the existing force_page_cache_ra and restoring the original index. Existing native callees handle EOF, allocation and locking. The compiler consumes the changed C translation unit through the existing source compiler/packager. The normally loaded body has226BPF instructions. No added verifier/runtime/compiler check or effects refusal is on this experiment's path. Native callees and the support machinery remain trusted.

Use E7's existing image-link cgroup publication and owner detach. All five support boots report verified1, trusted0, native0, pipeline_bugs0, linked1 and restored1. Scope lasts for the cell; closing the owner restores the original. No automatic access-pattern detector or assumption-change retirement is claimed.

Both minimal kernels disable advice syscalls. The requested FADV_RANDOM prefix is therefore excluded as an invalid tuned baseline. The actual main matrix is stock default and the working vda read_ahead_kb=0 knob; support additionally has the scoped policy. Discover/restore the initial queue value and leave vdb unchanged. Fio advice is disabled throughout. Both kernels also disable TIMERFD, so the identical fio binary uses its upstream poll helper, selected through generated feature configuration without editing fio source.

Five boot pairs alternate stock/support order and rotate cell order. Primary time includes fio launch and completion; fio read runtime is reported separately. Device completed reads and512-byte sectors are sampled around both processes, with zero in-flight requests before the final sample. No tracing runs in these ten timing boots. Raw outputs: results/uc1-specialized/e4-policy/boot-*/guest. results.csv has all50cells, summary.csv group medians/ranges, and paired.csv per-cycle ratio medians/ranges.

## Results

Selected strided file, five observations per row:

| Kernel / policy | Process elapsed median [min,max], s | Fio read runtime median, s | Device reads median |512-byte sectors median |
|---|---:|---:|---:|---:|
| Stock default |26.136 [12.779,39.541] |25.464 |4098 |32808 |
| Stock readahead-zero |33.716 [13.461,45.816] |32.990 |4098 |32784 |
| Support default |20.063 [12.929,36.479] |19.652 |4098 |32808 |
| Support readahead-zero |22.019 [8.902,61.834] |21.682 |4098 |32784 |
| Support scoped policy |6.557 [1.423,16.753] |6.305 |4096 |32768 |

These group medians are different statistics from the median paired ratios below. Do not divide group medians and label the quotient a paired result.

| Scoped elapsed / control elapsed | Selected median [min,max] | Selected faster | Peer median [min,max] | Peer faster |
|---|---:|---:|---:|---:|
| Stock default |0.269461 [0.035995,1.310979] |4/5 |0.871321 [0.587190,2.061626] |3/5 |
| Stock readahead-zero |0.296664 [0.031065,0.447490] |5/5 |1.146537 [0.507441,1.394192] |2/5 |
| Support default |0.326845 [0.064374,0.756983] |5/5 |1.050647 [0.728686,2.982563] |2/5 |

The unselected random peer has median4097reads/33088sectors under both stock controls and4095/33072 under the scoped cell. Its group elapsed median is23.279s under the scoped cell versus33.892s under stock readahead-zero, but its **paired** elapsed median ratio is1.146537. This illustrates why the paired observations and their spread must stay visible. No aggregate-throughput or zero-neighbour-cost claim follows.

All50cells transferred exactly16MiB with zero fio errors and zero child statuses. All ten controllers exit0 and retain TSC. These are I/O completion/error observations, not a buffer-content oracle or a general correctness proof.

## Engagement and admission

The separate corrected untimed witness is results/uc1-specialized/e4-policy/witness-99-support. Its first selected-device request is four pages with lookahead3 under default, then one page with lookahead0 under readahead-zero: the stock knob actually engages. The scoped worker emits page indices0,16,32,48,64,80,96,112 within about72us. The random peer retains ordinary one-page/random readahead rather than acquiring the sparse eight-request pattern. This is a behavioral execution witness, not an independent BPF program-PC/call counter. Native pread function tracing does not cover the selected worker consistently, so exact syscall correlation is not claimed. All witness timings, including its79s peer observation, are excluded from the main summaries.

The sectors/requests change by far less than1%. The supported explanation is overlap of sparse read requests, not less data read or a few removed BPF instructions. The normal verifier admits the changed226-instruction body in every main support boot, but native force_page_cache_ra and its callees are not established as verified by this experiment. No effects check or protection against a malicious author is established.

## Repairs and excluded setups

- Initial stock boot had no virtio device because olddefconfig dropped the driver options under VIRTIO_MENU=n. Enabling the existing menu in both cached normal builds fixes transport. A proposed module-only shortcut was abandoned because unmodified Linux requires its built-in virtio anchor.
- mke2fs represented an all-zero fixture as holes. Before any fio measurement, replace it with allocated nonzero data and retain the inode/extents observation.
- Fio's host-detected timerfd feature aborted before workload I/O. Select its upstream poll fallback. One attempt lost that generated feature selection during make clean; the corrected builder restores the target configuration after clean. Failed boots retain their nonzero child statuses and are not gains.
- The first normal-admitted publication faulted before workload execution. task_view_slot returned NR_syscalls for a non-syscall function, then indexed one beyond the syscall table and overwrote the first program binding. Kernel e98264657 defaults the lookup result to -ENOENT using the existing equality predicate; the caller then uses its ordinary text binding path. This adds no condition/refusal and fixes every non-syscall instance. The normal-load/publication/workload/restore path subsequently completes in the witness and all five support timing boots. The kernel commit was pushed after the positive KVM witness.
- The unavailable FADV_RANDOM prefix is retained under advice-unavailable and excluded. Repeat the entire five-pair matrix with the working queue knob; do not count ignored advice as tuned stock.
- After an SSH interruption, completed support artifacts were missed and a redundant native relink was started. It was stopped, the intact matching artifacts retained, and the later slot-fix build used for every main support boot. Repackaging after that unrelated lookup-only change waited on a shared toolchain build lock; stop that waiter and reuse the already source-compiled policy object. Native calls resolve at actual load, and every main boot performs a fresh normal load on the final kernel.

Raw failure directories and command logs remain under the experiment's raw root. They are setup boundaries, not native fallback, negative performance results or admissions that never ran.

## Limits and conclusion

This is a strong bounded latency gain for this synchronous strided fio workload and tested stock controls, with a real default-stock reversal, large shared-host variation and an observed peer latency cost. Device counts resist timing noise but do not show reduced data I/O here. The storage backend and its physical caches are not controlled; a quiet-host repetition is needed before treating the precise speedup magnitude as a final paper number.

The devices are separate for attribution, so this is process/cgroup selection for one file, not a demonstration of all scope granularities over the same file. Explicit userspace WILLNEED/async-prefetch strategies, other application workloads, whole-AOT kernels and automatic whole-call-chain specialization are not measured. No universal safety/noninterference or buffer-content claim follows.

Conclusion: a normally verified changed Linux readahead body can be scoped, exercised and restored, and it improves the selected real I/O workload against the tested stock configurations. It does not preserve peer latency or establish automatic specialization/full-AOT superiority. Continue with the common cohort's incomplete export guest, the five frame-change AOT boot pairs, E1 and E2. E4 supplies a measured policy opportunity rather than another fixed-argument case.

## Current persistent-tree replay entry

The current runner requires --tree and takes its Native/compiled image pair,
compiler, source headers, unit make rules and userspace SDK from that one
configuration tree. It no longer creates separate stock/support kernel builds
or reads the archived Workspace input folders. The historical stock/support
results above remain their original cohort. A current replay compares the
matching Native and compiled images, not a newly built stock kernel.

The prepare phase incrementally builds the existing controller, fio 3.36 and
the original 256 MiB nonzero ext4 payload in runtime/measure/Makefile, then
packages page_cache_sync_ra through runtime.link.source_proposal. Fio keeps
its upstream make tree; its configured timerfd helper is disabled only when
the target kernel lacks that syscall, as in the original E4 guest build.
No compiler products are deleted to rebuild them.

The policy remains handwritten in policy.c. Its C wrapper includes the
original pagemap and mm/internal.h declarations, followed by the policy.
Job 89 built the workload assets but stopped in the former wrapper before
policy compilation: renaming page_cache_sync_ra while including readahead.c
also changed tokens during the repeated tracepoint macro expansion. The
wrapper now compiles only the policy definition and its original declarations;
it does not rename or duplicate the original translation unit. The shared
source adapter uses Clang dependency files for included headers/policy inputs
and keeps byte-identical frontend IR's mtime. No admission rule is added.

Submit run.py --tree TREE --run current-preparation prepare under flock
TREE/.lock through the existing queue. This stage establishes no admission,
scoped execution, filesystem performance or automatic specialization result.
The original fio workload, paired order, scopes, peer device, cold-cache steps
and result oracles remain unchanged for the later filesystem-capable run.
