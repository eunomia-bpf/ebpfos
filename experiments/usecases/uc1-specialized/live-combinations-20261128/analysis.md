# Live combinations

## nginx2177 continuous switch

One retained wrk4threads/32connections process ran91s, with90per-second observations; service/client stayed running through publication and withdrawal. Nominal before/middle/after request rates are27437.886/216307.230/31922.590req/s; median per-window p99 values6.371/0.1775/6.2515ms. seconds.csv holds every window; these p99 summaries are not pooled phase percentiles. Boundary windows include the transition. Full wrk reports8301201completed requests,0socket/status errors and overallp998.21ms over91.1s.

Existing loader's publication transaction38.692830ms; detach3.923440ms. Actual requested publication at30.000759s, eligibility ready30.509458s; eligibility disable starts60.009428s, completes60.027518s, callbacks drained60.048415s, entry restored60.302759s (relative to client start). These control-plane durations are not a claim the entire service paused for that duration.

Actual trusted2/verified0 publication/restoration2/2/errors0. Before/during/after full response bytes equal the native nginx oracle; final service shutdown0. Middle kernel replies6463449. The field during_oracle_kernel_hits=236 is a concurrent interval delta containing live-client traffic, not236oracle-only replies; do not subtract it as a known oracle count. Existing connections initially stay stock; normal nginx keepalive connection renewal permits new accepted sockets to use the published callback. No forced client reconnect.

Live histogram reads are not atomic and consume observer CPU; worst capture552.482ms and maximum header/bin count skew1050. All windows retained, no smoothing or rerun. Raw histogram deltas, native client output, events, control timings, publication and host-contention data are in nginx-2177/raw.tar.gz. Per-second latency uses the original uncorrected recorded samples; final wrk applies its own correction separately.

## Remaining authorized work

Redis continuous switch and two simultaneous Redis processes/cgroups remain to execute with the unchanged kept Redis package. Copier only after research and coordinator selection. Earlier five-pair results are separate and unchanged.
