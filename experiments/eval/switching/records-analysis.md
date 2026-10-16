# Linking requests under BusyBox, with stable-version record work

Ordinary272-entry loaded-switch medians are13.93ms and10.78ms across twelve
requests each. Ranges are2.53–52.06ms and2.97–24.77ms. These timings are
observations, not a performance improvement over EV13 or an attribution to
record work, which runs later under a selected version. All concurrent BusyBox
checks and1,632 active/restored entry-byte snapshots pass across the six guests.

Raw: `results/ev-eval-20261016-14/`. Each compiled guest alternates twelve
loaded272-entry versions during BusyBox work and runs fixed record workloads
after selecting each version. Only the memory predicate differs between the
two resident versions. [Every request](records-requests.csv),
[load costs](records-loads.csv), [heartbeat windows](records-disruption.csv).

Loaded-switch request time combines transport, native text patching and
publication. Load time includes preparation, authority, admission and JIT;
it is not isolated verifier time. A userspace heartbeat records intervals
that overlap loaded-switch requests and those outside them. It is not a
kernel stop-time bound, and scheduling noise remains in the observations.
Ordinary and counted guests are reported separately.

The concurrent workload here is BusyBox. Each record process begins under
a stable selected version; its table is not retained across a publication
point. No mid-transaction disruption or record recovery is claimed. Existing
old graphs remain retained for suspended frames; full stack drain, physical
retirement, state undo and layout migration remain open. The installed source
path still uses direct entry jumps; this evaluation adds no product-call checks.
