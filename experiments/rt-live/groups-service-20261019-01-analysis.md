# Compatible per-process versions serving persistent credential requests

Raw: `results/rt-groups-demo-20261019-01/`. Final runs are
observed-service-overlap and observer-free cost-service-pipe. The original,
paired and incompatible component objects,controller,source/native image,
contracts and compiler remain those published857aa1dc7. The same source→verify→
named-task pipeline is used;the public application-plan helper selects service
transport andtools/rt.py run executes it. The retained matching ed435a749
image-imports71 supplies both separate native and compiled kernels;checkout
pin bb9c7a44d is untouched. No component source,verifier,permission,budget,
KOperation or ordinary-call routing operation changes in this step.
[Exact executable inputs](../../archive/experiments/rt-live/groups-service-20261019-01-data/identities.csv).

## Actual workload and simultaneous versions

Two provided local services run in distinct process groups on guest CPUs1/2.
Both inherit one4,097-GID Linux group_info,initialized once before controller
fork. One client requests a complete group inventory;the other alternates an
allowed and an absent membership. A selected server receives a request through
an anonymous pipe,calls the real getgroups syscall,checks every returned GID,
constructs a full-array digest/count/membership response,and replies through a
second pipe. The client checks the full response and records its actual input
GID and decision. Native/compiled request results are compared directly.
Each1,024-request batch includes one client fork and drain;it does not fork
BusyBox per request. This is a supplied functional IPC workload,not a
third-party production service or an isolated syscall-loop measurement.

Both existing algorithms run together in the mixed/opposite windows,at the
original Linux entry with ordinary syscall callers. Scalar does32-bit copies;
paired does64-bit pair copies plus an odd tail and ordered scalar fault retry.
Uniform selections and a separately loaded scalar control remain in the plan.
Uniform here applies to these two groups,not every process in the kernel.
[Public command](../../archive/experiments/rt-live/shared-groups/README.md),
[actual bindings/requests](../../archive/experiments/rt-live/groups-service-20261019-01-data/commands.csv).

Final four workload KVM boots pass **98,304 complete IPC requests,768
compatibility checks and48 native-equal output comparisons**. All final
windows overlap. The observed pair attributes **18,558 compiled calls** to
the actual selected servers,with216 warmup-child calls excluded. Version1/2/3
probes use distinct slots,including the scalar-copy control. Both algorithms
and both process groups observe the same nonzero group_info identity.
[Calls](../../archive/experiments/rt-live/groups-service-20261019-01-data/counts.csv),
[objects](../../archive/experiments/rt-live/groups-service-20261019-01-data/objects.csv),
[overlap](../../archive/experiments/rt-live/groups-service-20261019-01-data/overlap.csv),
[summary](../../archive/experiments/rt-live/groups-service-20261019-01-data/summary.csv).

The existing compatibility obligations are unchanged:fixed group/credential
layouts;zero kernel write rights in the good versions;immutable shared state
with normal Linux credential references;no new lock order or asynchronous
component callback;clients drained before their own selection changes;peer
versions remain independently active. The previously verified incompatible
ngroups writer still refuses when offered,and selection/journal stay intact.
The current common loader re-verifies every offered good candidate on the
actual image. Count,negative/short/larger arrays,bad address and both255/256-GID
fault prefixes match native in every application window. Code rollback does
not undo completed user copies. Shared user-buffer races,mutable competing
writers,layout migration,worker/IRQ routing and physical reclamation remain
outside the acceptance claim.

## Measured benefit and the mixed-policy limitation

CLOCK_MONOTONIC_RAW brackets complete request/response latency,including IPC,
server work and response validation. The batch makespan includes one client
fork,all request work,logging and child drain inside its interval. Compatibility
checks,warmups,outer client initialization,switch commands and final metadata
export are outside those intervals. The cost pair has no observer/sample
objects. This supplies neither an isolated binding cost nor a new per-call
median/tail for getgroups. Every tail and native sham is retained.

With both groups choosing paired,matched-native median request ratios are
**0.93238/0.93257** (about6.7% shorter). Both-client completion ratios are
0.93868 and0.87704 in the two windows. With different algorithms active
simultaneously,the paired inventory server has ratios0.93464 and0.98604
(6.54% and1.40% shorter),while the unchanged scalar authorization server has
ratios1.32146 and1.39125 (32.15% and39.12% longer). **The mixed assignment loses
jointly:1.24676/1.31610**,about25–32% longer to finish both clients.
[Every request distribution](../../archive/experiments/rt-live/groups-service-20261019-01-data/distributions.csv),
[matched ratios](../../archive/experiments/rt-live/groups-service-20261019-01-data/contrasts.csv),
[actual joint makespans](../../archive/experiments/rt-live/groups-service-20261019-01-data/batch-contrasts.csv).

This establishes a bounded observed benefit for the paired implementation,
including while its peer uses the scalar version. It does **not** establish
a mixed-policy benefit or beat the best uniform choice. Both services perform
full group queries,so this pair supplies no conflicting best policies:paired
wins for both. The initial native-sham joint ratio1.4585 and later0.9548/0.9951
also show why one median must not become a universal speed/zero-overhead claim.
The scalar-copy control retains the slower scalar behavior. The unchanged
compiled scalar regression remains a compiler/framework cost to remove.
No general causal performance guarantee follows from two chronological windows.

**New linked names0**;getgroups was already linked. The complete concurrent
read-only demonstration now includes real IPC work,per-version attribution,
negative compatibility,rollback and measured per-service benefits/tradeoffs.
Full mutable PoC6 and usefulness experiment2 (mixed beats any uniform policy)
remain unaccepted. Neither complete pipe nor allocation replacement is claimed.

## Failed attempts retained and repaired without changing checks

The first socket service aborts at startup because the retained image has
CONFIG_NET disabled. Its native/compiled pair remains unaccepted;the actual
image configuration and socket-source snapshot are retained. Pipe transport
needs no image or kernel change. The first pipe observed pair completes its
outputs,but16-request windows do not overlap in14 cases. Its exact intervals
remain diagnostic. The final observed repeat uses1,024 requests per client and
passes the unchanged actual-overlap check;the already valid1,024-request cost
pair is retained without a needless rerun. No failed attempt supplies final
compatibility or benefit credit.
[Attempts](../../archive/experiments/rt-live/groups-service-20261019-01-data/attempts.csv),
[short-window failures](../../archive/experiments/rt-live/groups-service-20261019-01-data/short-overlap-failures.csv).

The analysis supports parameterized observed/cost runs and derives sample
counts from actual process tables. Actual request GIDs/decisions are now in
the shared plan's native differential. It uses the same loader/guest runner;
there is no per-experiment runtime. CSVs are split below1MB each,with all
98,304 request rows retained. Raw remains until this analysis/extract is pushed.
Disk:two RT build roots are748MiB/877MiB. The preceding1,728,036,495-byte
retirement is already pushed in6262169ec;no new raw is removed before this step.

## Later validation correction

The [poisoned-buffer repeat](groups-service-fresh-20261019-01-analysis.md) finds
that this checkpoint reused a previously good user output array. Its new
client poisons every response before the syscall, passes both complete KVM
pairs, and does not confirm the roughly6.7% request benefit reported above.
Use that stricter repeat for current copy-validation and benefit acceptance;
this checkpoint remains the record of the earlier actual runs.
