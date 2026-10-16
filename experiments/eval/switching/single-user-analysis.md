# Switch the verified revision while preserving refused-update behavior

Both ordinary compiled guests complete twelve loaded old/new switches under
background BusyBox/memory work. Their median request latencies are2.64/8.17ms,
with ranges1.63–6.75 /4.01–39.85ms. The interval includes request-map update,
kernel publication and response readback, not isolated patching or verifier
time. Raw: `results/ev-eval-20261016-12/`.
[Requests](single-user-requests.csv), [loads](single-user-loads.csv),
[heartbeat intervals](single-user-disruption.csv).

Two counter-on guests switch between the previous and revised policies and
refuse12 new faulty admissions while a valid version stays active. Entry
bytes, manager state, subsequent data/fork checks and positive real-call
windows remain valid after each refusal. No publication request is made for
rejected code. Counter-on and observer-on update durations are not ordinary
switch-cost estimates.

The new user-count condition needs no layout change or migration. Both
resource-triggered lifecycle rollbacks restore native code but retain
fragmentation and ENOMEM until ordinary source calls repair the known regions.
No general effect inverse, physical retirement or complete suspended-stack
drain is established. This is a one-entry experiment, separate from the
current267-entry switch timings and image.
