# Workqueue scheduling does not count requests

**Native diagnostic; zero eBPF admission credit.** Four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. A blocker holds a
private ordered queue. Four threads each submit 1,024 distinct IDs/payloads
with work already pending, then another 4,096 requests after disabling/canceling
the pending invocation. Join producers, rebind to a new native body, enable,
queue once, release and drain. Both bodies share the FIFO consumer.

| Observation, per case | Store on successful enqueue | Retain in locked FIFO before scheduling |
|---|---:|---:|
| False returns while pending | 4,096 | 4,096 |
| False returns while disabled | 4,096 | 4,096 |
| Stored / delivered requests | 0 / 0 | 8,192 / 8,192 |
| Missing requests | 8,192 | 0 |
| Duplicates or wrong payloads | 0 | 0 |
| Old/new callback invocations | 0/1 | 0/1 |

All five cases match expectations: one negative and four retained repetitions.
All 32,768 retained requests arrive exactly once. Module unload reports no
warnings. This fixture defines each submitted ID as a retained request;
Linux's enqueue API supplies no such request-acceptance contract.

Pending cancellation takes 0.45–0.91 µs with no callback executing. Rebind,
enable and drain take 137.36–303.58 µs per 8,192 requests, including release
and scheduling. Pending/disabled producer phases take 0.424–0.854 /
0.483–0.665 ms including thread creation/join. These measurements establish
neither ordinary-call cost nor latency bounds.

A false enqueue return identifies neither request count nor payloads.
Canceling an invocation leaves independently retained source requests intact;
one explicit resumption drains them without replaying scheduling attempts as requests.

**Open:** both native bodies remain allocated; producers finish before
resumption. Reopening arrivals, overflow/backpressure, self-requeue, layout
migration, arbitrary registration discovery, code unloading and eBPF admission
are untested. Cleanup clears containers/entry, destroys the queue and frees requests.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native independent-request retention control | 0 | Expected IDs/payloads checked; eBPF comparison unrun |

[Raw console/build logs, identities, commands and analysis](../../../../../results/px1-work-requests-20261010a).
Image read in place; temporary module/initramfs removed.
[Full record, command and follow-up question](../../../../../archive/history/2026-10-10-proto-work-request-coalescing-rounds.md).
[Request-accounting lesson](../../../../../archive/lessons/delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request).
[Preservation audit](../../../../../results/docs-cleanup-work-request-coalescing-20261010.tar.gz).
