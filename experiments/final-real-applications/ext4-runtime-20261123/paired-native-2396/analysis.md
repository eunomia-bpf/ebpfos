# Native ext4 implementation: ten alternating compilation/service pairs

Question: can the different upstream ext4 package replace the image version
through a real build/service workload, roll back cleanly, and show a measured
difference? Job2396 uses frozen c6426300d8 Native, 2048 MiB/four vCPUs on
host CPUs0–3, the retained Native-ABI package2381 and the same approved
map_create holder in both arms. Ten pairs alternate image/upstream order,
with the original libbpf build,5s warmup,30s nginx/Pg windows and million
Redis requests. No frozen kernel,image,backend,JIT,verifier,loader or
application is rebuilt. Worker CC/LD/AR counts are0/0/0;make is not invoked.

| Metric | Image median | Upstream median | Median paired upstream/image |
|---|---:|---:|---:|
| libbpf build seconds |18.239091|17.985416|0.938852|
| nginx requests/s |49,869.060|45,146.755|0.981927|
| nginx p99 ms |14.335|14.785|0.876086|
| Redis SET requests/s |9,169.830|18,924.090|2.268684|
| Redis SET p99 ms |19.231|17.455|0.928510|
| Redis GET requests/s |27,582.860|46,112.330|2.569753|
| Redis GET p99 ms |11.075|4.739|0.597049|
| PostgreSQL TPS |2,298.694|2,299.637|0.948201|
| PostgreSQL p99 ms |40.8165|41.579|1.038898|

All twenty launches/builds/ELF validations/pg_amcheck checks,sixty service
workers and eighty phase byte checks return zero. Every upstream arm loads
842 actual trusted programs,zero normal-verified,publishes/restores800
entries and36 operation maps,with transaction/publication/restoration/
pipeline errors zero. All twenty captured kernel logs have zero BUG/Oops/
OOM markers. The previously reported42 entries without resident bindings
remain the package's call-surface boundary. Full receipts,validation and
host context are exported here;original full guest archives stay on phobos.
Twenty before-apps memory snapshots are available;post-run snapshots are
absent from this cohort.

The ratio column is the median of ten within-pair ratios,not the ratio of
marginal medians. All pair ranges remain in comparisons.csv. Host contention
strongly differs: image/upstream median peak load1 is9.775/6.495,with ranges
5.16–18.82/4.55–8.72. Median summed four-vCPU run-queue wait is347.773/49.771s,
with maxima749.564/54.703s over full guest windows up to376.242/80.677s.
These sums are not wall-time percentages. Redis GET ratios range0.970086–
17.328056;no outlier is discarded. The observed changes cannot isolate
implementation effects from this host contention.

Conclusion: both Native and AOT now have ten clean full-package lifecycle
pairs under compilation plus services. The observed throughput/tail
differences are reported with their host limits;they are not an isolated
implementation speedup. These windows lack a switching-pause observer.
Separate global HTTP/Redis windows2410/2411 measure syscall wall and response
gaps,while2400 collects AOT simultaneous-composition/body evidence.

Automatic reader2412 started after Pueue Done but before2396's completion
callback wrote receipt.json,so it failed before reducing the data. Raw
measurements remain complete. Corrected host reader2413 completes20 windows/
10 clean pairs/10 receipts,with missing_queue_artifacts empty and CC/LD/AR0.
Its transport records absent queue attachments explicitly rather than
discarding completed application results or inventing a receipt.
