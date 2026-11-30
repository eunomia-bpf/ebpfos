# Real applications on retained images

This family runs real application comparisons and component updates on retained kernel images. The [plan](plan.json) records each command, input dependency and exact queue trial; per-workload directories retain results, host observations and execution limits.

Job1950, trial1795335715809015311, completes ten alternating Native/AOT nginx pairs on the frozen isolation image. The median paired throughput cost ratio is 1.1424121275 (Native/AOT); the median paired p99 ratio is 0.8765810209 (AOT/Native), with 0 request-error pairs. The p99 ratio spans 0.4361932228–2.4437428243. These contended observations retain both signs and do not establish a uniform performance effect. See [nginx report](nginx-1950/analysis.md), [pair rows](nginx-1950/pairs.csv) and [results](nginx-1950/results.csv).

Reproduce the same application protocol with the retained matching images and prebuilt applications:

```sh
python3 tools/eval/workloads/applications.py --tree /workspaces/store/trees/edit-loop-native --run final-nginx-example --applications /workspaces/store/apps/static --apps nginx --database postgres --pairs 10 --warmup 5 --duration 30 --redis-requests 1000000 --cpus 0-3 --pin-vcpus
```

The example uses four pinned vCPUs, five-second warmups and 30-second measurements. Add `--dry-run` to inspect preparation. The command consumes existing inputs; image restoration and component preparation are separate recorded steps.

Original raw output is under `/workspaces/store/trees/edit-loop-native/raw/attribution/20261122-final-real-nginx`. It includes 20 guest arms, 40 endpoint memory snapshots and per-arm host contention. Host load1 maxima span 6.69–10.09. The registered-program counter interface does not enumerate every statically linked body, so the total dynamically executed AOT definition count remains unknown.

The original raw path is on the producing system and is not present in this documentation Workspace. Retrieve the matching retained inputs and archives to reproduce that cohort; the committed tables remain available independently.
