# TRIED permits another wait and another mapping owner

An entered fault retains its file owner while a retry looks up the address
again. With ALLOW_RETRY still set, TRIED does not forbid another legal wait
or force the next lookup to use the same mapping.

## What happened

On 2026-10-10, [9d942b06](https://github.com/eunomia-bpf/ebpfos/commit/9d942b06df8a223461e0ae63165de6c8d7c44bed)
published the bounded native control and its adjacent CSV.

The [third-fault prototype](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/README.md)
ran 56 real KVM cases. After original page-one and page-zero callbacks slept
and returned RETRY, the replacement page-zero fault entered with TRIED set.
It took its own file pin, dropped mmap's read lock and slept too. Main removed
that mapping and either left a hole or bound a third owner. All third
callbacks resumed against their original replacement file and layout with
zero VMAs and their pin as the sole file reference.

## Root cause

TRIED was set in both the third sleeping entry and final owner's ordinary
entry. It is a legal repeated-retry context when ALLOW_RETRY remains set,
as Linux's own flag contract states. It does not mean another owner cannot
be entered, or that a further finite wait is forbidden. The native fixture
retains the mmap lock preconditions; signals and arbitrary retry chains were
not tested. No kernel or verifier rule changed.

The entered owner and current address mapping are separate. Keeping the
former alive does not freeze the latter or the user buffer. The source
lookup/flag explanation matches the observed owner and destination snapshots;
there was no guest instruction trace. [Analysis](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md).

Hole copies returned `64 + offset` uncopied bytes. Rebound copies returned
64 and finished the prefix with 112 bytes from the third owner: 56 overwrote
stored first-owner bytes and 56 filled sentinels. The middle owner contributed
none. All four blocked snapshots matched. Ordinary hole cases erased 28
stored bytes; underscored hole cases retained 28 beyond reported progress.
All 140 objects, 420 pages, 252 VMA opens/closes and 168 explicit pins balanced.
Third-unmap bodies took 4.55–26.44 µs; three deliberate 10-ms timers account
for most of the copy time of 30.443760–32.302810 ms. ERMS/FSRM were absent.

## Options and trade-offs

Refusing every TRIED callback is a simple shortcut but loses this legal Linux
continuation. Treating all retries as the original owner avoids lookup work
but can use stale mapping/layout facts. Pinning the entered file and performing
normal address lookup preserves the measured behavior, with lifetime tracking
and potentially repeated waits. The compiled runtime must retain the source
retry/lock contract under [design Components](../design.md); these bounded
native waits establish neither stock admission nor eBPF runtime performance.

## Decision and rule location

The Linux flag/lookup rules remain in native source. The runtime's ownership
and quiescence obligations live in [design Components](../design.md), tracked
by [implementation.md](../implementation.md). The
[native fixture](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/probe.c)
is diagnostic, not product dispatch.

The [analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md)
cite `results/px1-mapping-copy-third-fault-20261010a/`. Compressed raw is
retained. No BPF admission, layout migration or per-process kernel was tested.
LS maintains the lesson index.

## Notice it early

Observe entered file identity, VMA edges, pins and the next address lookup
independently. Read the flag contract before classifying a retry as illegal.
Retain full destination buffers and returned copy counts; progress and effects
are different facts on this path. Endpoint markers are not code quiescence.

## Related lessons

[Final fput can leave release pending](final-fput-release-pending.md),
[release-created work](px1-deferred-release-work.md),
[duplicate output labels](case-input-snapshot-name-collision.md#duplicate-case-output-label),
[copy prefix effects](kernel-nofault-copy-prefix.md).
