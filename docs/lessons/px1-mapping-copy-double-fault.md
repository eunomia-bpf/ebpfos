# One copy can enter two separately sleeping callbacks

An outstanding copy can enter a second sleeping fault after its first
callback returns. Each entered callback needs its own source-defined owner
reference; keeping that owner alive neither restores the removed virtual
mapping nor erases destination stores already made by the copy.

## What happened

On 2026-10-10, [commit `5ea07b22`](https://github.com/eunomia-bpf/ebpfos/commit/5ea07b229527656cd429c3a9b19430a0f4ab06a8)
published the following later-fault control and retained its execution data.
The [double-fault prototype](../../experiments/proto/archive/process-versions/mapping-copy-double-fault/README.md)
ran 56 real KVM cases. Page one's fault pinned the original file, dropped
mmap's read lock and slept. Main removed that page and discarded page zero's
translation. After the first callback returned VM_FAULT_RETRY, native copy
recovery entered a new page-zero callback. That callback took its own file
pin, unlocked and slept. Main removed page zero alone or both remaining
mappings before its wake. Both callbacks resumed against the original reader
and page magic in every case.

When both remaining mappings were removed, the second pin was the reader
file's sole reference. There were no VMAs, yet the original endpoint remained
valid until that pin was put. With page two retained, its VMA supplied a
second file reference and the endpoint remained alive until final cleanup.
One completed callback does not end the containing copy or prevent later
original callback entries. Every separately entered wait needs the lifetime
reference its own source contract requires; an earlier callback's pin cannot
stand in for it.

## Root cause

The file pin protects the entered callback's owner, not the source virtual
address. Removing page zero during its sleep made recovery fail there too:
every copy returned `64 + destination offset` uncopied bytes, reporting
`prefix - offset` copied. First- and second-sleep destination snapshots were
identical. Ordinary 8-byte-prefix copies erased 56 already stored bytes with
zero padding; underscored copies retained 56 already stored bytes beyond
reported progress. Other guards were intact. An entry-level restart of this
copy must account for prior destination stores and reported progress, rather
than assume that a sleeping recovery callback has made no visible changes.
This is an obligation exposed by native behavior, not a tested restart design.

Both native callback entries had flags 2580, without USER or TRIED; initial
user prefaults had flags 2644. The new fault entry came from byte recovery
after the original word-copy fault. ERMS/FSRM were absent. No signals or
other copy paths were tested. Second-unmap bodies took 4.65–27.37 µs;
20.369390–21.126330-ms copy ioctls include two deliberate 10-ms waits.
All 56 objects, 168 pages, 168 VMA opens/closes and 112 explicit pins balanced.

The byte-recovery account is inferred from the recorded flags, counts and
bytes together with local source and host disassembly, without a guest
instruction/register trace. Both sleeping entries independently took and
released a pin; a completed-counter update precedes actual fput and return.

## Options and trade-offs

Preserving both entered pins follows Linux's lifetime protocol and retains
the measured callbacks despite mapping removal; it costs the outstanding
references and waits. Using only the earlier pin would not cover the later
entry, and keeping a file alive does not make its former user address
readable. Preventing or rebinding future entries before retirement needs
the actual mapping, fault and exclusion protocol and additional runtime
effort; it was not implemented here. Restarting the copy must account for
prior stores and zero padding, rather than treat every sleeping callback as
an untouched entry. Stock bounds and reference checks establish their own
modeled facts, not a whole-operation drain or general code-lifetime proof.
These alternatives fit [design P4/P5/Safety](../design.md); the two deliberate
waits do not measure compiled switching overhead.

## Decision and rule location

[Design Safety and object operations](../design.md) own continuing methods,
restart obligations and old-version retirement. Preserve each source wait's
owner protocol and distinguish reported copy progress from observed writes.
No compiler, runtime, verifier or retirement mechanism was added here.

Native writer/module owners kept code and allocation resident. Recorded
callback completion precedes fput/return and is not proof of machine-code
quiescence. No component switch or retirement was performed. The
[analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-double-fault/analysis.md)
cite `results/px1-mapping-copy-double-fault-20261010a/`; compressed raw is
retained, including both exact serial insertions joined only in the
extractor's parsing view. LS maintains the lesson index.

The native setup is Linux #63, GCC 13.3.0 and QEMU 8.2.2 in four-vCPU KVM.
The CSV has 56 rows, 298 columns and 90,300 bytes. Its source explanation,
retained serial recovery and native outcomes establish no compiled BPF result.

## Notice it early

Observe every separately entered callback, its own pin and remaining VMA
references across both sleeps. Capture blocked and completed destinations
before cleanup. Keep callback end counters separate from machine-code
quiescence, and mapping removal separate from owner release.

## Related lessons

- [Recovery enters the original fault method again](px1-mapping-copy-prefix-refault.md).
- [Retry can overwrite changed prefix bytes](px1-mapping-copy-prefix-mutation.md).
- [Resident but unreadable mappings](px1-mapping-copy-prefix-protection.md).
- [Native retry versus entry restart](px1-mapping-retry-copy.md).
