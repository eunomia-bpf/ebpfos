# Ordinary users run prepared process policies, 2026-10-16

Two BusyBox-launched process groups now create their file mappings, import a
later policy, rebind and call it as UID/GID1000. Real, effective and saved IDs
all match; effective, permitted and inheritable capabilities and supplementary
groups are zero. The trusted supervisor retains privileged publication.
The saved KVM image and existing view/operations interfaces are unchanged.

Separate native/compiled four-CPU, 2-GB KVM guests each pass:

| Observation | Per guest |
|---|---:|
| Capability-free worker groups / temporary descriptor courier | 2 / 1 |
| Successful imports from the matching-UID courier | 2 |
| Denied root-supervisor imports / denied diagnostic view creations | 2 / 2 |
| Missing/closed-source import refusals | 4 |
| Old-policy batches still correct after these refusals | 8 |
| Updates / no-ops / VMA binding replacements | 9 / 3 / 79 |
| Real split checks / earlier policy checks | 28 / 1,130 |
| Shared alias bytes checked | 25,165,824 |
| Errors | 0 |

The root supervisor delegates its already opened device and prepared initial
view descriptors. Workers drop supplementary groups, all three UID/GID
values and capabilities before creating any policy mappings. The common
RAMFS files are owned by UID1000. Neither view selection nor the existing
binding/rebinding operations need administrator capabilities for the caller's
own mm. Attempts to create a view still return `EPERM`; holding the inherited
device descriptor does not grant publication authority.

After both groups start, the same live RT manager loads and publishes the
64-KiB-boundary policy. Old unprivileged callers continue during that interval:
the compiled counter differences establish at least **8,293,376** whole policy
calls, versus 39,936 native. As in the preceding run, the first batch in each
difference is discarded. The interval includes loading, verification, JIT
capture and publication; these are progress counts, not throughput comparisons.

The supervisor then forks a descriptor courier, which closes unrelated
inherited descriptors and execs a small C program. Exec discards the
supervisor's inherited address space before the courier drops to UID/GID1000
with empty capability/group sets and makes itself dumpable. Workers cannot
import from the root supervisor
(`EPERM`), but standard Linux ptrace permission checks allow `pidfd_getfd`
from this matching-UID courier. The courier closes its source descriptor,
then exits and is reaped before the first new-version call. After the root
source handles also close, imported table references alone retain the new
graph. Later calls, missing/closed-source refusals and final graph retirement
all pass. No credential override, new import service or weakened permission
check is introduced; this establishes the matching-UID, dumpable case only.

Both groups use different versions in every phase, among deny-all, allow-all
and aligned split policies. They verify the same shared-file bytes while
Linux's page-cache/fault implementation remains shared. Earlier COW/fork
checks and real RT entry readback, switch and restoration pass. The manager
again publishes eleven views and refuses ten requests, with 176/21 processed
instructions; policy graphs verify at 6/8/11 instructions, two functions each.

Aligned-policy callback-plus-loop medians are **2.432 ns aligned / 2.432 ns
unaligned compiled**, versus **1.836 / 1.836 ns native**, from 640 windows of
1,024 calls per argument class. Credential changes, transfer and selection
are outside the timed loop. These are window averages from one resident code
copy per version, not syscall tails or causal comparisons with earlier
copies. The saved image includes the previously compared, unchanged 71-byte
caller prefix. No per-call version-selection instructions are added.

Host-only attempt `results/pp-delegated-20261016-01/` stops before KVM because
the raw kernel capability header leaves `__user` undefined in C++. A local
annotation shim lets permission diagnostic `results/pp-delegated-20261016-02/`
pass, but source review finds its forked courier still has the supervisor's
address-space snapshot. Final `results/pp-delegated-20261016-03/` execs the
standalone C courier before dropping privileges and becoming dumpable.
Credential inspection now uses installed userspace headers in C, removing the
mixed C++ capability include and annotation shim entirely. No attempt reads
private supervisor memory; the address-space concern was found by source
review, not a demonstrated leak. All three attempts retain actual commands,
sources, binaries and failures. Exact image:
`results/pp-aligned-image-20261016-01/bzImage.gz`, Linux7.1.8 #6,
Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
2,048-subprogram cap. No whole-image batch or kernel/verifier/budget change.
Native attachment/rebinding remains diagnostic; publication and policy bodies
are verified eBPF. General direct-call routing, VMA-field-reading policies and
full current RT workload integration remain open.

[IDs/capabilities](../../archive/experiments/pp-process-versions/delegated-data/delegated-credentials.csv),
[permission results](../../archive/experiments/pp-process-versions/delegated-data/delegated-permissions.csv),
[source-process lifetime](../../archive/experiments/pp-process-versions/delegated-data/delegated-owners.csv),
[outcomes](../../archive/experiments/pp-process-versions/delegated-data/delegated-outcomes.csv),
[attempts](../../archive/experiments/pp-process-versions/delegated-data/delegated-attempts.csv),
[progress](../../archive/experiments/pp-process-versions/delegated-data/late-progress.csv) and
[costs](../../archive/experiments/pp-process-versions/delegated-data/aligned-costs.csv) reproduce with
`delegated_report.py --run results/pp-delegated-20261016-03 --failed-run
results/pp-delegated-20261016-01 --pre-exec-run results/pp-delegated-20261016-02
--out <directory>`.
`rt_run.py --delegated-views` builds only the focused C/C++ callers,
controllers and small BPF objects, then uses the saved image.

After evidence commit `42ddb8c61` was pushed, the three owned build trees
were removed: 104,202,240 allocated bytes (99.4 MiB), with no live process
references and no remaining PP build trees. The [retirement CSV](../../archive/experiments/pp-process-versions/delegated-data/build-retirement.csv)
and `results/pp-delegated-20261016-03/build-retirement.json.gz` record this
cleanup. All three raw attempts, compressed sources/binaries and borrowed
kernel/SDK inputs remain available.
