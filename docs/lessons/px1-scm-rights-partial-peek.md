# A truncated MSG_PEEK does not discard the queued file suffix

Partial descriptor installation during a peek affects a temporary file list,
not the message's original owners. Applying consuming-receive cleanup to
that list would prematurely retire files still available in the queue.

## What happened

On 2026-10-10 [7426aaa6](https://github.com/eunomia-bpf/ebpfos/commit/7426aaa6),
the [partial-peek prototype](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/README.md)
and its [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/measurements.csv)
ran in real KVM Linux. Two distinct reader files were queued in a Unix
datagram, with their source descriptors and sender closed. Peeks had ancillary
space for both files but only zero, one or two free descriptor slots.

Each peek installed exactly the available prefix and reported `MSG_CTRUNC`
when fewer than two slots were free. Both queued readers remained present
even after all peek-installed copies closed and a 30 ms hold. Every later
consuming receive installed both original files and passed both payload
checks. All 72 objects were eventually freed with clean reader releases.

Raw is `results/px1-scm-rights-partial-peek-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md) records
four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2. Peeks install 36 descriptors;
later consuming receives install 72 and compare 2,304 payload bytes through
the original methods. Descriptor numbers can be reused; their equality does
not establish file identity. Reader presence records final release, not
numeric references, and repeated run totals are not summed.

## Root cause

`unix_peek_fds` in
`kernel/net/unix/af_unix.c` uses `scm_fp_dup` to duplicate the entire queued
list. Partial installation and destruction in `scm_detach_fds` affect this
temporary copy. They leave the message's original list intact. Removing a
peek's installed descriptors cannot retire code still reachable through the
queued owners, including the suffix that the peek failed to install.
Inference: collapsing queued, temporary and installed references into one
transfer loses the Linux duplication effect. [Source and close observations](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).

## Options and trade-offs

Reusing consuming-receive cleanup is cheap but destroys owners Linux retains.
Keeping all three reference classes and their real release paths costs
compiler/runtime effect analysis and preserves later delivery and original
methods. Retaining old code indefinitely is conservative but blocks
reclamation; closing the peek copies alone cannot justify reclamation.
Stock memory safety does not establish these ownership/drain facts. This
fits [design component ownership and switching](../design.md), with additional
compiler/runtime effort. The imposed hold and elapsed syscalls, including
large retained outliers, are not reference-count or switching costs.
[Timing limits](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).

## Decision and rule location

Keep those owner lifetimes distinct in the component effect ledger. This
native diagnostic executes no eBPF or replacement; writers and control also
retain native module code. It is a bounded observation rather than a proof
for every receive error. [Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).
The obligation lives in [design Components, data and versions](../design.md);
no eBPF ledger is implemented here. [AGENTS.md](../../AGENTS.md) owns faithful
execution scope and forbids promoting this native control to a safety proof.

## Notice it early

Vary descriptor capacity separately from ancillary space; test zero, one
and two slots in both send orders. Close every peek copy before checking
queued owners and later full delivery. Preserve the source identity/method
check alongside numeric descriptors. One exact module-summary interleaving
is removed only from the parsing view; complete console fragments supply
the measured row, with no expected values filled. [Case/extraction evidence](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).

## Related lessons

[Consuming partial installation](px1-scm-rights-partial-install.md),
[repeated peek owners](px1-scm-rights-peek-owners.md),
[socket aliases](px1-scm-rights-socket-alias.md).
