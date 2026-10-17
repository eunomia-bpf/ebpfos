# A socket queue can retain a file with no installed descriptor or active call

A descriptor census and an active-call census can both be empty while a file still owns its original operations. A Unix socket message carrying an ancillary file reference is another owner; ignoring it would allow retirement while the file remains reachable.

## What happened

The 2026-10-10 [6ff53604](https://github.com/eunomia-bpf/ebpfos/commit/6ff53604) commit records the queued-file control.

The [queued SCM_RIGHTS prototype](../../experiments/proto/archive/process-versions/scm-rights-queued-file/README.md)
ran 36 native KVM cases with ring/linear objects. After sending a reader,
closing its only installed descriptor, closing the sending socket and holding
the receiver queue for 30 ms, the reader file remained present in every case.
There was no read entry, active read body or registered wait during that hold.

The trap is counting only descriptors and entered calls when deciding whether
a component's operations can retire. A queued ancillary file reference still
owns the original open file description. Closing the sender does not clear
the receiving socket's queue. Twelve full receives installed a descriptor that
retained the original method/layout and read matching bytes; final descriptor
close released the reader. Twelve receives without ancillary space reported
`MSG_CTRUNC` and released it. Twelve receiver closes dropped the queued owner
and released it as well.

The source accounts for those owners. In
[scm_fp_copy](../../kernel/net/core/scm.c), `SCM_RIGHTS` obtains a file reference
with `fget_raw`. [unix_attach_fds and unix_scm_to_skb](../../kernel/net/unix/af_unix.c)
move the file list into a message queued on the receiving socket. Full receive
uses [scm_detach_fds](../../kernel/net/core/scm.c) to install descriptors, while
truncation drops uninstalled files through `__scm_destroy`. Receiver close
purges messages in `unix_release_sock`; the message destructor also destroys
the file list. Preserve those native reference and cleanup paths when compiling
the socket and file components; a descriptor census is not an ownership census.

The [analysis and CSV](../../experiments/proto/archive/process-versions/scm-rights-queued-file/analysis.md)
record all outcomes, timings and retained compressed raw. Reader presence is
an endpoint-lifetime observation, not a full reference count. The companion
writer kept each allocation alive for inspection, and native module owners
kept code mapped. All 36 allocations were ultimately freed. This bounded
single-process diagnostic does not exercise eBPF, code replacement, Unix-socket
reference cycles or global code retirement.

The [36-row analysis/CSV](../../experiments/proto/archive/process-versions/scm-rights-queued-file/analysis.md) cite `results/px1-scm-rights-queued-file-20261010a/`: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2, four-vCPU/512-MiB KVM. Each action has twelve cases. Full receive installs a close-on-exec reader and transfers 384 matching object bytes across twelve reads; truncated receives and receiver close release the queued reader without a read. All allocations are freed after writer close. Source descriptors return EBADF before and after the hold; every queue remains readable during it. The complete console needs no row repair. Repeated module totals count one run, and discard-case sentinel/zero fields mean operations absent, not failed receive, EOF or zero-time reads.

## Root cause

The [native SCM and Unix-socket paths](../../kernel/net/core/scm.c) transfer a real file reference from ancillary input to queued message storage. Closing the sending socket does not purge the receiving socket's queue. Receiving with space transfers that reference to a descriptor; truncation or message destruction drops it. The observation measures endpoint presence until final release, not the number of file references. Inference for replacement: a retirement analysis limited to descriptors and entered bodies would miss this reachable owner; no actual retirement was attempted.

## Options and trade-offs

Counting only installed descriptors or active bodies is cheap but misses all 36 held queued readers. Preserving source reference acquisition, message ownership and destruction matches Linux without a new per-call accounting scheme. Rebinding queued files at view selection would change their retained methods/layout; maintaining each object's own operations fits [Design P4/P5/P10](../design.md). A complete ownership analysis also needs cycles and garbage collection, which this single-process datagram control does not cover. Native owners pin code during inspection, so file lifetime here is not a compiled replacement or stock admission result. Accounting/analysis effort and retirement latency require separate work; terminal-call times include receive setup and cleanup, not switch costs.

## Decision and rule location

[Design objects and Safety](../design.md) own object-bound operations and safe retirement. The [prototype source/analysis](../../experiments/proto/archive/process-versions/scm-rights-queued-file/README.md) records this additional source owner and cleanup paths. This is a runtime obligation from Linux's ownership semantics, not a product gate or a completed effect-ledger implementation.

## Notice it early

Follow references into socket messages and destruction paths, not only task descriptor tables. Close all installed reader aliases, verify EBADF, and inspect the held object before exercising full receive, truncation and queue discard separately. Retain the companion writer/native module pins in the reported scope. Keep all timing extremes: the [analysis](../../experiments/proto/archive/process-versions/scm-rights-queued-file/analysis.md) retains the first send/receive outliers and watchdog diagnostic without claiming a measured cause or callback timestamp.

## Related lessons

[Exit with retained aliases](px1-pipe-reader-exit.md), [successful exec files](px1-pipe-reader-exec.md), [descriptor restart rebinding](px1-pipe-restart-fd-rebind.md), [queued callback state](px1-queued-callback-state.md), [outcome column meaning](result-outcome-column-selection.md).
