# Peeking at a queued file can create owners without consuming the message

Not consuming a socket message does not make a receive free of ownership
effects. A peek can install new descriptors; later queue removal leaves
those independently published references alive.

## What happened

On 2026-10-10 [46f54cfc](https://github.com/eunomia-bpf/ebpfos/commit/46f54cfc),
The [repeated-peek prototype](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/README.md)
ran 36 native KVM cases with ring/linear objects. Every `MSG_PEEK` left the
tagged datagram readable. Full peeks installed two distinct reader descriptors
per case in 24 cases. Both retained the original layout/method and read
successive checked payloads from the same object. After queue removal and
first-descriptor close, the second descriptor still owned the file; it remained
alive during a 30 ms hold and released on final close.

Raw `results/px1-scm-rights-peek-owners-20261010a/` and the
[36-row extract](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/measurements.csv)
retain close order. Forty-eight installed descriptors in 24 full-peek cases
are references to the case objects, not 48 independent allocations; those
cases compare 1,536 payload bytes. The [analysis](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md)
identifies four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. All 36 allocations are freed.

## Root cause

Message consumption and descriptor installation are separate effects. Removing
the queued owner cannot undo references already installed by peeks. Twelve
controls peeked without ancillary space: each returned `MSG_CTRUNC` and installed
no fd, while leaving the original queued owner alive. A consuming no-space
receive, by contrast, removed the queued owner while retaining any descriptors
installed by earlier peeks.

In [Unix datagram receive](../../kernel/net/unix/af_unix.c), the non-peek path
detaches the queued file list; the peek path calls `unix_peek_fds` to duplicate
it instead. [scm_fp_dup](../../kernel/net/core/scm.c) takes a reference to each
file. [scm_detach_fds](../../kernel/net/core/scm.c) installs those it can return
and destroys the temporary list, while
[receive_fd](../../kernel/fs/file.c) retains the file for its newly installed
descriptor. Preserve these reference effects when compiling socket operations;
neither a peek nor a queue purge is an inverse for every installed reference.
Inference: a model based only on whether the datagram remains queued misses
the owners created at successful descriptor installation. [Source and close
observations](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md).

## Options and trade-offs

Treating peek as read-only simplifies effect analysis but loses Linux's
descriptor/publication behavior. Tracking the queue and every installed
reference costs compiler/runtime effort and permits retirement only after
their actual releases. Retaining all old methods avoids premature retirement
but can prevent reclamation; queue-only drainage cannot justify reclamation.
Stock verification does not replace these source ownership facts. The
choices fit [design component ownership and switching](../design.md), with
native Linux as the oracle. Timed intervals include different operation
sequences and a 30 ms hold; they supply no isolated reference cost or
switching/performance choice. [Analysis and timing limits](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md).

## Decision and rule location

Preserve peek's descriptor installations and queue duplication as separate
effects under [design Components, data and versions](../design.md). No eBPF
ledger or replacement mechanism is implemented by this control.
[AGENTS.md](../../AGENTS.md) owns native differential evidence and prevents
promoting bounded observations to a retirement proof.

## Notice it early

Use repeated peeks, both sufficient and absent ancillary space, and remove
the queue independently from closing installed descriptors. Check the same
open file description's successive payloads, final release and inactive
calls/waits. Retain raw row fragments when console diagnostics interrupt a
record; the analysis's single observed-shape repair adds no expected cells.
[Case and repair evidence](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md).

The [analysis and CSV](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md)
document all outcomes, timings, raw output and one repaired console-message
interleaving. Reader presence is a lifetime observation, not a reference count.
The companion writer kept each allocation inspectable and native module owners
kept code mapped. All 36 allocations were ultimately freed. This bounded
native diagnostic executes no eBPF or component replacement and does not prove
global code retirement.

## Related lessons

[Queued files](px1-scm-rights-queued-file.md),
[partial installation](px1-scm-rights-partial-install.md),
[file and in-flight owners](px1-pipe-inflight-fd-rebind.md).
