# Scheduler callback grouping cost

Question: can several real priority-scan steps share one verified callback
without changing the source exit or reducing the original iteration allowance?

Setup: RT's complete 135-original scheduler object, real Linux globals and
the same direct bindings, native objects and native measurement image used in
the preceding priority-loop study. `cpupri_find` is still admitted in WK's
latest completed scheduler table,183356Z. Native and compiled forms run in
separate KVM guests on the same inputs. Five forms also alternate across three
resident copies; every timed window compares returns and complete object bytes.

Result: **four source steps per callback save259–266 ns** on 99–100-bucket
scans against the cleanup control, positive in every loaded copy. Separate
KVM median ns/call for 32-call windows:

| Buckets | Native | Previous step-inline | Cleanup | Two steps | Four | Eight |
|---|---:|---:|---:|---:|---:|---:|
|0|5.63|24.06|25.00|24.38|25.00|25.00|
|9|16.56|110.00|98.75|91.25|83.13|81.88|
|49|71.25|474.70|457.51|408.45|356.89|341.88|
|100|133.44|939.39|906.89|794.70|696.27|667.83|

Eight's extra gain over four reverses between copies; prefer four here.
Cleanup alone also reverses on long cases. **Nine KVM guests, 35 successful
full-object admissions, 207,552 matching windows /2,329,440 timed calls.**
See [analysis](analysis.md), [per-input costs and tails](comparison.csv),
[paired differences](paired-summary.csv), [code](code.csv) and [frames](frames.csv).
The transformation preserves source operations and safety obligations; ordinary
cleanup shares proven redundant checks. The normal verifier checks the whole
object with unchanged limits in both measurement
and RT native-entry contexts. It introduces no source bound or work cap.

What it teaches: callback entry and saved-state handling are a measurable part
of this loop's cost. Grouping trades larger generated code and more proof work
for fewer callback entries. It retains the 72-byte record and checked object
reads, so substantial excess over native remains.

[Exact U/V/P/RT handoff](handoff.md). This prototype adds zero real entries;
RT's separately measured live group remains110. Historical fixed-object timing
coverage remains100/135, with 35 untimed;99 of those100 are admitted in the
latest189-body WK table. These are different compiler/image cohorts.

Raw: `results/proto-sched-priority-callback-groups-20261015-01/`.
