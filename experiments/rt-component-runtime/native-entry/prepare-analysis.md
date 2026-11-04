# Compiled cleanup for a refused candidate component

The runtime now owns a loaded but unpublished program prefix and releases it
when a later candidate fails verification. A real timer-entry rejection closes
three earlier program descriptors, preserves the published primary component,
and permits a fresh-object retry. A stale cleanup epoch cannot close the retry,
even when its descriptor number is reused. Separate native and compiled KVM
runs pass 161 checks; a fresh run of the preceding eleven-entry mode passes 138.
The replaceable set remains eleven entries. No new BusyBox function is claimed.

The product change is [program_batch.c](../../../runtime/link/compiled/program_batch.c)
and its header. The existing compiler translates this C through the retained
runtime pipeline into verified eBPF. The C++ fixture prepares objects, supplies
buffers, invokes the compiled manager and checks results. It does not perform
the prefix reversal. Python only orchestrates compilation, guests and reports.
No compiler, verifier, kernel, registration or KOperation rule changes.

## Candidate selection and the actual entry failure

Both `kernfs_active` and `calc_wheel_index` admit in WK's completed
`20261014T163005Z` open-boundary measurement; their exact rows are in
[wk-candidates.csv](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/wk-candidates.csv). They are small originals on
BusyBox paths. The first tests active-state acquisition at kernfs operations;
the second places timer expirations and returns a bucket expiration through
its caller's output pointer. The timer can be exercised without network or
file leases by actual BusyBox reads of a terminal with VMIN=0 and VTIME=1.
This retained image has terminal support, but lacks NET and FILE_LOCKING.

The matching older execution image's `kernfs_active` source also contains
preemption GS instructions and `preempt_schedule_thunk`. Its source preparation
correctly refuses an unlifted instruction. No new KOperation or native wrapper
is introduced to force this component through. That attempt has no KVM credit.

The timer body is read in place from the retained execution image's original
`kernel/time/timer.o`, selected recursively and passed through the existing
C++ source-ABI, field and context tools and LLVM pipeline. No original body
is rewritten. Its actual tracing replacement entry rejects the primitive
`unsigned long *` output: `R3 invalid mem access 'scalar'` at instruction 42,
after 28 processed instructions. Its static-function type tag is unsupported
in this entry. A BTF name does not confer writable caller-frame authority.
WK's admitted body and this rejected actual entry have different contexts;
neither result supersedes the other. The original native entry is not switched.

The first failed timer load exposed an ownership gap in preparation: already
loaded candidates had no compiled program-descriptor journal. Process exit
would eventually clean descriptors, but was the only fallback for that prefix.
This step adds immediate, structured cleanup within the compiled runtime.
It does not claim complete compiled ELF/BTF/map preparation.

## Program ownership and retry

A zero-initialized `ebpfos_program_batch` has one serialized owner, eight owned
slots, a count, a recovery flag, an epoch, the original load failure and a
separate cleanup error. The capacity describes its own storage, not a cap on
Linux work. A successful load records its returned descriptor before advancing
the epoch. A failed BPF load records the error and releases the successful prefix
in reverse order. Each completed close clears its slot and updates the count.
Only complete release advances the epoch. A failed close retains the cursor
and prevents another append; the implementation supports retry, but this run
does not inject a close failure. Preflight capacity refusals keep the prefix owned; stale and exhausted epochs
refuse before an effect. The owner must not reset or restore an old journal snapshot.

The load and release routines retain checked local array cursors across helper
calls. Earlier versions reloaded externally stored counts after load or close,
losing the verifier's bound. They were rejected at 992 and 1041, processing 3,609
and 3,869 instructions. The final manager admits at 4,848 with the unchanged
1,000,000 limit. [Verifier extracts](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/failure-verifier.csv) retain
both failures and the final results; no verifier analysis is changed.

Writable maps retain independent ownership. Duplicating an already loaded
program with its observation map correctly returns EBUSY and processes zero
instructions, with the exact exclusive-map diagnostic. Preparation therefore
opens the same object with fresh maps. After candidate FD closure, immediately
retrying those same maps also returned EBUSY in an earlier attempt. Deferred
program retirement explains that outcome (inference); FD closure does not
establish retirement. The final retry prepares another fresh object without
waiting for an assumed reclamation delay. BTF, maps and buffers stay owned by
object preparation and are closed there after the program journal is empty.

The final [history](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/preparation.csv), with the primary eight-entry
component already published at epoch one, is:

| Operation | Result and owned state |
| --- | --- |
| Load three fresh filesystem candidates | FDs 102/103/104; count 3, epoch 3 |
| Attempt actual timer replacement entry | EACCES; three closes, count 0, epoch 4; failure=-13, cleanup error 0 |
| Prepare fresh maps and retry one program | FD 102 reused; count 1, epoch 5 |
| Delayed release for epoch 4 | ESTALE; every journal byte unchanged; FD 102 remains open |
| Release epoch 5 | FD 102 closed; count 0, epoch 6 |

All three old descriptors are checked EBADF before retry. The successful retry
and final release are checked through the actual descriptor table. The primary
registration journal remains byte-identical throughout the challenge. Only
the preparation input buffer is restored by the fixture; the ownership journal
is never restored. These candidates are never attached or given execution
credit. Closing their FDs does not remove a live registration or establish
physical reclamation.

## BusyBox switching and separate native comparison

`results/rt-candidate-cleanup-20261014-06/` is the final run. The two existing
components retain their original eleven entries and two compiled versions,
one object per component/version. The primary source module and all four field
authority tables remain [byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/source-regression.csv).
The filesystem module additionally contains the diagnostic timer body; its
old whole-module identity is therefore not claimed. Member calls remain BPF
subprogram calls; ordinary source calls read no new preparation journal.

The primary group publishes before the cleanup challenge, then the filesystem
group publishes through its own compiled journal. Eight held exec switches and
eight held file-open switches keep each call in its original version. Sixteen
partial-update failures reverse their changed prefixes. Subsequent workloads
do not advance retired observations. Filesystem removal reaches ABSENT/epoch 10
while the primary stays active at 9 and byte-unchanged. A live file preserves
its completed contents through removal. All eleven originals have actual
BusyBox callers in both versions. This remains independent compatible
publication; it is not atomic publication across incompatible layouts.

Seventeen BusyBox outputs match separate native Linux. File, type, exec and
mapping split/merge comparisons each retain 256 cases; scheduler calculations
retain 1,024 matches to recorded native scalar results. Each guest additionally
performs 32 actual terminal timeout reads: BusyBox `dd` returns success and an
empty file after at least 50 ms. Output, errors and attributes match; elapsed
times are not expected to be identical. The native boot records 32 actual
BusyBox timer input/index/output tuples. Both compiled timer versions replay
all 32 through a known writable syscall packet and match all 64. Those packets
admit at 117 processed instructions; they do not repair or admit the actual
replacement entry. [Terminal cases](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/terminal-cases.csv),
[recorded inputs](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/wheel-samples.csv), [replay](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/wheel-replay.csv).

The 161 current checks comprise 102 primary checks, including all reached
verifier limits and the expected ownership/pointer refusals, plus 59 component,
preparation and timer differential checks. The fresh prior-mode run,
`results/rt-prepare-multi-regression-20261014-01/`, passes 94 primary plus 44
component checks:138 total. This exercises the changed preparation invocation
order without the new program journal or timer diagnostics. Saved 119 filesystem
and 130 rseq checks are re-extracted separately; they are not fresh executions.

## Timing, failures and scope

[Preparation and filesystem timings](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/timings.csv) and
[primary timings](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/primary-timings.csv):

| Operation | Median | Samples |
| --- | ---: | ---: |
| Timer refusal plus three program closes | 0.843 ms | 1 |
| Fresh candidate program retry | 0.420 ms | 1 |
| Final candidate program release | 2.530 us | 1 |
| Eight-entry switch | 3,620.179 ms | 8 |
| Three-entry switch | 1,355.189 ms | 8 |
| Three-entry removal | 664.581 ms | 1 |

The preparation samples measure compiled manager invocation, not the preceding
host object preparation. Switch samples include deliberate held calls,
diagnostic observations and L 1 grace periods. Ordinary mmap/touch/munmap
medians are 68.861 us native and 70.491 us compiled; small fork/exec/wait medians
are 1.398/1.627 ms. These measurements do not isolate switching overhead or prove
zero overhead. Real program IDs, BTF targets, lengths and JIT lengths remain
in the program tables. No verifier budget is raised.

All nine raw roots are retained in [runs.csv](../../../archive/experiments/rt-component-runtime/native-entry/prepare-data/runs.csv):

- `results/rt-busybox-kernfs-20261014-01/`: host source-preparation refusal; no guest.
- `results/rt-busybox-wheel-20261014-01/`: native completes; actual timer entry refuses in compiled KVM.
- `results/rt-candidate-cleanup-20261014-01/` and `-02/`: native completes; compiled manager rejects lost append/release bounds.
- `results/rt-candidate-cleanup-20261014-03/` and `-04/`: native completes; duplicate candidate load returns EBUSY; run 04 reads an empty non-recovering journal beforehand.
- `results/rt-candidate-cleanup-20261014-05/`: native completes; three candidate descriptors close after EACCES; immediate same-map retry returns EBUSY.
- `results/rt-candidate-cleanup-20261014-06/`:161 checks pass, including the expected actual-entry refusal.
- `results/rt-prepare-multi-regression-20261014-01/`:138 fresh prior-mode checks pass.

Every guest uses real KVM, four vCPUs, 1 GiB and the retained L 1 image
`.build/rt-native-entry-20261014-01/image-final`, source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
The reported image has the existing generic L 1 substrate and approved verifier
extensions; it is not an unmodified stock kernel. LLVM 18.1.3 and the separate
retained component/runtime compiler bundles are unchanged. Final executed
source and runner snapshots match the files. Both final pairs of consoles
have no warning, oops or stall marker. Expanded failed work is archived and
checked before deletion, after this analysis and its 63 CSVs are pushed.
Canonical IR, BTF and images stay in place. No whole-image batch runs.

General source-effect discovery, full compiled object preparation, complete
caller-frame authority for the timer output, incompatible all-user layout
migration and reclamation remain open. Finite compatible switching and cleanup
checks do not establish the frozen complete composition proof or 80% BusyBox
coverage. The runtime correction retains those boundaries while making an
actual failed preparation reversible.
