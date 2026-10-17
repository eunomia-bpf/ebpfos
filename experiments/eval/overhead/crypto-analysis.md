# Authenticated encryption has two completed controls

The native and unchanged-copy boots pass 20 fixed jobs with matching output.
Fifteen full crypto commands produce 90 cases: 368,640 measured encryption/
authenticated-decryption pairs plus 46,080 warm pairs. Message sizes are
64, 1,024 and 16,384 bytes, with one persistent protected key/nonce/counter
allocation per locked or explicit-unlock mode. Protection calls and crypto
run together inside each measured pair; COW/access/tamper checks run outside
the timer. [Whole jobs](crypto-workloads.csv), [all cases](crypto-cases.csv).

Only one guest per completed control has run. Revised-policy, reversed-order
and counted comparisons remain unexecuted by EV. No crypto benefit, per-call
compiler cost or confidence interval follows from these partial timings.

Raw EV snapshot: `results/ev-eval-20261017-42/ev-handoff/`; initial failed guest: `results/ev-eval-20261017-42/diagnostic-unlock-order/`. WK owns subsequent results under `primary/`. This snapshot contains only two corrected KVM controls.
