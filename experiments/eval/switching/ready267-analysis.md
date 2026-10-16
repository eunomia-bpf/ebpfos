# Switch 267 current functions together under ordinary work

Each of two ordinary compiled KVM guests completes twelve loaded switches
of the267-entry set while background BusyBox work runs. Median request
latencies are19.64/12.28ms, with ranges11.99–36.14 /7.98–24.01ms. Every timed
request succeeds. Raw:
`results/ev-eval-20261016-11/ordinary267-fixed/`.
[Every request](ready267-requests.csv), [loads](ready267-loads.csv),
[heartbeat intervals](ready267-disruption.csv).

The interval includes request-map update, kernel text publication and
response readback. It is not isolated patching or call-stack drain time.
Native entry bytes are restored after the terminated-workload stimulus and
recovery work completes. Heartbeat gaps overlapping loaded-switch windows
and those outside are retained separately; they include ordinary scheduling
and host effects and are not a causal disruption bound.

All267 bindings fit one set after sizing the evaluation request array for
its manifest. No kernel capacity, verifier budget or call-path mechanism
changes. Current counted timings, the older-image setup failures and
one-entry memory-policy switches remain separately labeled. Earlier254
latencies used a different image/object cohort; more entries are not the
only difference. The runtime still retains published code and does not
establish physical retirement, complete stack quiescence, layout migration
or a general source-effect inverse. The inherited subprogram-cap limitation
and partial-native execution scope remain.
