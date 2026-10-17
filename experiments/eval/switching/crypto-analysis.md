# Unchanged compiled copies switch during the crypto control

The compiled control records 12 loaded switch requests, from 9.220 to
11.965 ms (median 9.730 ms), including transport and publication. These are
request durations, not isolated instruction-patch costs. All recorded entry
observations match; crypto commands after each of six active refusals and
a fresh command after native restoration complete. [Requests](crypto-requests.csv).

This partial reader does not establish intersections with timed crypto pairs,
maximum workload disruption or an in-flight-call property. Revised-policy
switching and reversed-order controls pass to WK.

Raw EV snapshot: `results/ev-eval-20261017-42/ev-handoff/`; initial failed guest: `results/ev-eval-20261017-42/diagnostic-unlock-order/`. WK owns subsequent results under `primary/`. This snapshot contains only two corrected KVM controls.
