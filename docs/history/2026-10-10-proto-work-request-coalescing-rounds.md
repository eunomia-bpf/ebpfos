# Work request prototype — retained report

Commands retain their original repository working-directory context.


## Original README

# Workqueue scheduling does not count requests

**Question.** Can the return value of `queue_work` account for distinct
requests arriving during a callback switch, including arrivals while its
work item is disabled?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2. A private ordered
queue is held by a blocker. Seed one pending work item, then four native
kernel threads each submit 1,024 distinct request IDs and payloads. Disable
the item, canceling its pending invocation, and submit another 4,096 requests.
Join every producer, bind the callback to a new native body, enable and queue
the item once, release the blocker and drain. Check every ID and payload,
including missing and duplicated deliveries.

Compare a negative policy that stores a request only if `queue_work` returns
true with four repetitions that put every request in a locked FIFO before
attempting scheduling. The callback drains that FIFO. The two bodies use the
same consumer; separate counters identify which version executed. The test
defines each submitted ID as a request that must be retained; Linux's enqueue
API itself supplies no such request-acceptance contract.

**Result.** All five cases produced their expected result, and the module
unloaded without warnings.

| Observation, per case | Store on successful enqueue | Retain requests independently |
|---|---:|---:|
| False returns while already pending | 4,096 | 4,096 |
| False returns while disabled | 4,096 | 4,096 |
| Stored requests | 0 | 8,192 |
| Delivered requests | 0 | 8,192 |
| Missing requests | 8,192 | 0 |
| Duplicates or wrong payloads | 0 | 0 |
| Old/new callback invocations | 0/1 | 0/1 |

All 32,768 requests in the four retained cases were delivered exactly once.
Pending-item cancellation took 0.45–0.91 microseconds; no callback was executing
at that point. Rebinding, enabling and draining 8,192 retained requests took
137.36–303.58 microseconds, including release and scheduling. The pending and
disabled producer phases took 0.424–0.854 and 0.483–0.665 ms, respectively,
including thread creation and joining. These timings describe this run;
they do not measure ordinary call overhead or establish latency bounds.

**What it teaches.** The same false scheduling result describes an already
pending work item and a disabled one. It neither counts requests nor identifies
their payloads. Canceling an invocation need not cancel requests held in the
source's own queue. Here one explicit resumption processes the retained queue
after rebinding, without replaying enqueue attempts as logical requests.

This is a native diagnostic with an explicit request registry and two retained
code bodies. All producers finish before resumption. It does not test arrivals
at reopening, overflow or backpressure, self-requeue, layout migration,
arbitrary registration discovery, individual code unloading, or eBPF admission.
At cleanup both callback containers and the entry were cleared, the queue was
destroyed and request storage freed.

**Raw.** `results/px1-work-requests-20261010a/`: `console.log.gz`,
`build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
`analysis.json`. The existing image was read in place and temporary module
and initramfs files were removed.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/work-request-coalescing \
  --out results/px1-work-requests-new
```

Follow-up question: can a producer arriving during reopening leave a retained
request stranded if the switch's last empty-queue check races with its enqueue?
