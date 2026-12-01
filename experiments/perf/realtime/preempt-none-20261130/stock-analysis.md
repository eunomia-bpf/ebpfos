# Stock configuration and scoped tick comparison

Current status: the coordinator19:05/19:12 instruction cancelled these planned comparisons and the repeated preemption pairs. No further prebuilt/unmodified-kernel comparison runs. Existing Native versus Native-plus-component results remain the use-case comparison. Both3080and3081numbers below are retained records, not grounds to restart this cancelled matrix.

Coordinator18:45/19:00 request. RQ6: 跑成eBPF相比原生的代价？
RQ7: 按作用域的内核能满足真实需求吗？ This headline comparison addresses
whether Native/stock gaps reflect configuration, and whether the scoped
PostgreSQL tick semantic repeats at256clients. Prior1395/11-25 baselines
lack this matched simultaneous-service/8vCPU and stock boot-parameter
control; earlier single scope cohorts cannot supply five paired values.
Positive,negative or mixed results change that explanation, not the RQ.
BBR's missing socket-owner prerequisite remains independent.

## Plan

Reuse stock Ubuntu7.1.8-070108-generic (1395/1407 retained binary), Native,
AOT and sched_tick package. No compilation/image replacement. Shape from
448272ae92:8vCPU (frozenNR_CPUS maximum),4GiB,host0-15,256pgbench clients,
8threads,-N/-Mprepared,max_connections288,snapshot-backed ext4 input.
Continuous HTTP/Redis neighbours remain root; PostgreSQL in/database.
The existing5s warmup stays unchanged; its actual transaction count is
reported, including0. Requested commands are archived in stock-requested-commands.json.gz as historical input; the active configuration and launcher were removed.

Four matched baseline boots, each3x30s image-only windows, no graph:
stock shipped/kernel-default clock; stock with
`nopvspin no-kvmclock no-steal-acc mitigations=off nokaslr transparent_hugepage=never`;
Native; AOT. Stock clocks are unforced/read back; Native/AOT retain the
existing TSC contract. Stock is the external baseline, flags a bundled
configuration ablation, Native/AOT an execution-layer comparison. Three
windows share each boot and are not independent boots.

Then one Native boot,10x30s image/scoped alternating windows,9switches,
seconds300 to cover the real run. Five nonoverlapping pairs are(0,1),
(2,3),(4,5),(6,7),(8,9); report all5ratios andmedian/min/max. Adjacent-pairs
also contains reverse comparisons; these are not additional repetitions.
The paired image windows retain the resident graph/policy-zero overhead;
they differ from the four uninstrumented image-only baseline boots.
The candidate removes only the sched_tick lazy-to-immediate branch, not a
full PREEMPT_NONE build. Actual tier,selection,updates/detach are recorded.

Host dry-run then finite stock-shipped3x3s real preflight verifies ext4,
virtio and services. Its numbers are setup observations. Existing Native/
AOT service paths need no separate smoke. The removed stock-comparison.py launcher was prepared to run all5
formal commands sequentially through the existing CLI, continuing independent
arms after a failure and retaining each returncode. It is no longer runnable. Raw output is shared
raw/driver-upgrade/stock-scope-<arm>-20261130, linked from ignored results.

Metrics: pgbench TPS/transactionp99 from raw transaction logs; HTTP/Redis
rate/p99 from raw request arrays. PostgreSQL completion/guest realtime and
network issue/host windows remain distinct, including late completions.
Existing payload/socket continuity,all Redis keys/replication,pgbench
failures,amcheck,controller andpublication/restoration checks remain fixed.
Every window/error is retained; no quiet-host selection or outcome filtering.
Official protocol references: [pgbench](https://www.postgresql.org/docs/current/pgbench.html),
[HTTP client](https://docs.python.org/3/library/http.client.html),
[Redis commands](https://redis.io/docs/latest/commands/).

Report all window values, median/range and each of five forward paired
ratios. For target Native and AOT separately, throughput fraction closed is
(stock_shipped-stock_adjusted)/(stock_shipped-target), preserving negative
or>100% values and undefined zero denominators. For additive decomposition
use one denominator stock_shipped-AOT: configuration delta,adjusted-stock
minusNative,Native minusAOT sum to the total. Include absolute gaps.
The bundled flags leave NO_HZ_FULL/SCHED_MC/build differences; residual is
not pure eBPF cost, and no single-parameter effect is identifiable. Fixed
order,cold/warm state,sharedhost,within-boot correlation andno instruction
witness bound causality. A gain/loss/flat/mixed result remains evidence for
this workload/shape, not the whole thesis. No paper source is changed.

Fresh plan review confirms executability, image-only no-library path and
stock binary identity. It requests explicit seconds300,exactly5forward
pairs,distinct Native controls and the denominators above. Scope: necessary
boot binary/command-line/clock selection only in the existing runner; all
kernel/compiler/image artifacts frozen. Finite preflight pending.

## Finite stock preflight3080

Job3080 returned0 in79.897761858s; actual stock clock kvm-clock before/after. The image-only path loaded/published0components. Three3s requested windows completed; pgbench,amcheck,controller andguest launch rc0; host passedtrue,HTTP continuity/errors0,7277Redis keys matched,replication resync delta0. These setup observations are not the formal comparison. Raw: raw/driver-upgrade/stock-scope-preflight-20261130.

| Segment | Service/side | Rate/s | p99 ms |
|---|---|---:|---:|
| 0 | http/selected | 465.376932 | 91.387145 |
| 0 | http/peer | 424.392032 | 75.3516 |
| 0 | redis/selected | 223.764334 | 304.047979 |
| 0 | redis-get/selected | 225.416951 | 302.832187 |
| 1 | http/selected | 216.511495 | 194.679436 |
| 1 | http/peer | 95.435988 | 559.980774 |
| 1 | redis/selected | 22.505800 | 1397.01765 |
| 1 | redis-get/selected | 23.075567 | 1396.135113 |
| 2 | http/selected | 731.010941 | 33.418845 |
| 2 | http/peer | 491.101313 | 51.08595 |
| 2 | redis/selected | 206.063456 | 104.341342 |
| 2 | redis-get/selected | 208.054408 | 91.402236 |
| 0 | postgres/selected | 0.000000 | undefined (0 transactions) |
| 1 | postgres/selected | 220.755138 | 3780.462 |
| 2 | postgres/selected | 8417.907163 | 176.849 |

All15rows retained in stock-preflight-results.csv. PostgreSQL warmup completed0transactions; timed total26930 with0failures,26081 assigned to windows and849outside. Its first window has0transactions andno p99, the next705/25376; initialconnection2903.954ms. The raw logs parse without error or missing populations. A report formatting attempt initially rejected the empty p99 field; the report now states undefined instead of inventing a value. No guest replay. The full command matrix remains unchanged after this real-path preflight.

## Stopped job3081: all retained numbers

The maintainer stopped3081. Queue status Killed,receipt returncode1,
151.077300026s between start/end. No matrix arm finished its full report;
no stock-adjusted,Native,AOT orfive-pair arm began. The first stock boot
emitted all3segment-end markers and host workers retained12network rows.
PostgreSQL final logs andguest export are absent; there is no retained PG
rate/p99 for these windows and no complete cross-kernel comparison.

Host-side report passedtrue:0errors,0HTTPcontinuityfailures,all8000Redis
keys matched,0resync deltas. This does not establish the missing guest-side
checks or arm completion. Six journaled process identities were checked by
PID andstart_ticks after cancellation;0matching non-zombie processes remain.
Raw directory: raw/driver-upgrade/stock-scope-stock-shipped-20261130;
results/stock-scope-stock-shipped-20261130 links it (untracked).

| Segment | Service/side | Requests | Rate/s | p99 ms |
|---|---|---:|---:|---:|
| 0 | http/selected | 21916 | 733.527600 | 29.24832 |
| 0 | http/peer | 24132 | 807.697027 | 29.22056 |
| 0 | redis/selected | 7825 | 261.902421 | 81.284087 |
| 0 | redis-get/selected | 7824 | 261.868952 | 78.45571 |
| 1 | http/selected | 31006 | 1031.109022 | 21.309707 |
| 1 | http/peer | 31491 | 1047.237767 | 21.097253 |
| 1 | redis/selected | 11484 | 381.902084 | 67.620051 |
| 1 | redis-get/selected | 11547 | 383.997158 | 67.866815 |
| 2 | http/selected | 30565 | 1012.850114 | 22.972601 |
| 2 | http/peer | 30509 | 1010.994410 | 22.237346 |
| 2 | redis/selected | 10771 | 356.924868 | 78.341754 |
| 2 | redis-get/selected | 10887 | 360.768827 | 75.293756 |

One cleanup commit removes the added stock-comparison.py launcher and active
stock-config.json, archives its input bytes, and removes only the stock boot
binary/argument/clock adapters added to network.py and kvm_guest. Existing
Native/AOT paths and all other workstreams' edits stay intact. The two modules
pass Python syntax compilation. No new guest,compiler orimage operation.
The BBR creating-socket owner prerequisite remains the published layout gap
(e07a888f3f); the cancelled comparison supplies no route around it.
