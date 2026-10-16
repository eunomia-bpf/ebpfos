# Whole-source versions switch during a retained record stream

Streams span all36 loaded requests: 33 version changes and
3 unchanged-version controls. Ordinary changed-request
medians are28.11ms / 16.00ms; controls are retained but excluded from those medians.
[Requests](source-requests.csv), [summaries](source-summary.csv),
[stream overlap](source-overlap.csv), [heartbeat](source-disruption.csv).

The same process also holds a transaction open in userspace while the
controller selects each healthy version, then resumes and commits the data.
Ordinary whole-transaction medians are16.63ms / 3.21ms, including deliberate
pipe waits, loading, publication and entry-byte inspection. These do not
measure publication alone. Six controlled updates and native rollback per
guest preserve the record data. No proof of kernel-frame drain or state
migration follows from a userspace pause.

Each stream block retains one systematic sample and its exact maximum per64
transactions. The overlap CSV reports retained peaks; it does not identify
all transaction tails or assign their duration to publication. Native controls
also have long scheduling gaps. Old verified code remains allocated; physical
retirement and general quiescence remain open.
Raw: `results/ev-eval-20261016-16/`. The borrowed Linux7.1.8 #6 image, four vCPUs/2GiB and actual TSC readbacks are retained. This is partial native Linux with the inherited2,048-subprogram cap, versus upstream256, and unchanged million-instruction limit.
