# Serialize live process-view updates, 2026-10-16

RT now has a C client for cooperating threads that update one process view.
It holds a process mutex across selector replacement and an object-rebinding
callback, pins both descriptor references, and restores the old selector and
descriptor flags if the callback fails. The callback must leave old object
bindings intact on failure. This extends the existing before-threads launch
client; ordinary policy calls take no new lock, lookup or reference.

Separate native/compiled four-vCPU/2GiB KVM guests run two BusyBox exec process
groups, each with two updater threads and a reader. Writers run on CPUs2/3;
readers run on CPUs0/1. Raw: `results/pp-updates-20261016-02/`.
[Outcomes](../../archive/experiments/pp-process-versions/updates-data/update-outcomes.csv),
[thread identities](../../archive/experiments/pp-process-versions/updates-data/update-identities.csv).

| Per guest | Direct dup2 control | RT serialized update |
|---|---:|---:|
| Completed rebinding requests | 24 | 24 |
| Real mprotect split decisions | 96 | 96 |
| Results differing from requested policy | 32 | 0 |
| Shared-alias / private-COW checks | 48 / 48 | 48 / 48 |
| Timed writer callback calls | 786,432 | 786,432 |

The control orders writer0's selection before writer1's selection/rebinding,
then lets writer0 rebind: both use writer1's version. The client serializes
selection, rebinding and the callback's observations. Every requested version
then supplies its own four shared/private and aligned/unaligned decisions.
The three versions are Linux's unchanged split denial, intentional allowance,
and the typed policy that allows only shared,64KiB-aligned splits. Each real
request uses fresh boundaries. Data and existing fault operations survive.
[Decisions](../../archive/experiments/pp-process-versions/updates-data/update-policies.csv).

At completed-round rendezvous, the two groups retain different policies in
five of six compiled rounds and two of six native rounds. Independent writer
ordering can also leave both with the same version; this is recorded rather
than counted as isolation failure. Both groups' mappings remain alive until
the rendezvous. [Coexistence](../../archive/experiments/pp-process-versions/updates-data/update-coexistence.csv).
Concurrent readers complete13,312 compiled /12,288 native calls in client
mode, with no mixed or invalid1,024-call window. The existing measurement
reader holds the mm read lock for a window; rebinding takes the write lock.
This is bounded concurrency evidence, not a proof of arbitrary whole-call
epochs. [Readers](../../archive/experiments/pp-process-versions/updates-data/update-readers.csv).

Six failed updates per guest cover negative descriptors, the lowest closed
positive descriptor, and an unrelated regular file. The first two return
EBADF before the callback; the last reaches the kernel's view-type check and
returns EINVAL. The original close-on-exec flags survive. All48 subsequent
real decisions and49,152 callback calls through existing and freshly attached
mappings retain the preceding version. The observed retained versions are0
in native and2/0 in compiled. Pinning the source before allocating a backup
also prevents descriptor allocation from accidentally validating a closed
source number. [Refusals](../../archive/experiments/pp-process-versions/updates-data/update-refusals.csv),
[retained mappings](../../archive/experiments/pp-process-versions/updates-data/update-retained.csv).

Client-mode callback-plus-loop medians are2.139–2.744ns/call compiled versus
2.734–3.340ns native. Field-policy private unaligned/aligned medians are
2.441/2.441ns compiled versus3.340/3.340ns native; shared cells are2.744/2.734ns
versus3.037/3.037ns. Each cell has64 windows of1,024 calls through one loaded
copy per version. Selection, locking and descriptor work precede the timer.
These are window averages, not syscall costs, individual-call tails or causal
speedups. The shared host remains uncontrolled; maximum client-mode windows
are37.686ns compiled /31.553ns native per call.
[Costs](../../archive/experiments/pp-process-versions/updates-data/update-costs.csv), [samples](../../archive/experiments/pp-process-versions/updates-data/update-samples.csv).

The three policy graphs freshly verify at6/8/18 processed instructions with
two functions each. [Programs](../../archive/experiments/pp-process-versions/updates-data/update-programs.csv).
All272 retained shared bindings, including230 scheduler functions, stay active
and restore;2,062 byte checks pass and36 complete compiled BusyBox blocks match
native. Earlier fork, reordered-export and concurrent-object workloads also
pass. The image, all272 shared objects/bitcode/write tables/native sites and
the60-byte ordinary `__split_vma` caller prefix remain unchanged. No kernel,
verifier, JIT or budget change, Linux-function recompilation or whole-image
batch. [Shared runtime](../../archive/experiments/pp-process-versions/updates-data/shared-runtime.csv),
[reuse](../../archive/experiments/pp-process-versions/updates-data/reuse.csv), [caller](../../archive/experiments/pp-process-versions/updates-data/call-path.csv).

The first paired run, `results/pp-updates-20261016-01/`, passes the same
functional counts while each group's threads inherit one CPU. It is retained
as a diagnostic; the second pair separates readers from writers across CPUs.
An early extraction invocation preceded the compiled output's arrival and
stopped on the missing file; extraction after completion passes.
[Attempts](../../archive/experiments/pp-process-versions/updates-data/attempts.csv). Both raw runs retain exact sources and
binaries. Tools remain GCC13.3, Clang/LLVM18.1.3 and retained Linux7.1.8 #6
with its inherited2,048-subprogram/million-instruction limits. The C++ header
build also passes. `updates_report.py` checks the preceding workload and
reproduces13 key CSVs, totalling216,186 bytes for the second pair.

This is a userspace RT client plus the existing experimental native VMA owner.
Every writer of the selected slot must use the same owner; fork/exec during
an update is outside this interface. New objects retain their creation
operations. The client does not provide general task-entry routing, layout
migration, rollback of arbitrary object state or suspended-stack retirement.

After evidence commit `4848b7e75` was pushed, both owned build trees were
removed with no live process references:571,486,208 allocated regular-file
bytes (545.0MiB). This is a file-block count, not measured net filesystem
reclamation. [Retirement](../../archive/experiments/pp-process-versions/updates-data/build-retirement.csv) records both
paths; raw and borrowed inputs remain. All13 generated CSVs still reproduce
byte-for-byte after deletion. Concurrent source edits remain untouched.
