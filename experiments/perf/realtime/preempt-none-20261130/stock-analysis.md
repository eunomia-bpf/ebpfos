# Stock configuration and scoped tick comparison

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
reported, including0. All commands are in stock-config.json.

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
AOT service paths need no separate smoke. stock-comparison.py runs all5
formal commands sequentially through the existing CLI, continuing independent
arms after a failure and retaining each returncode. Raw output is shared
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
