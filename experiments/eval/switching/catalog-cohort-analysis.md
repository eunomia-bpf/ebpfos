# Switching the current 282-entry cohort under load

Four compiled KVM guests make 48 loaded publication requests: four initial
native-to-compiled publications and 44 retargets between independently loaded
copies of unchanged admitted graphs. Ordinary retarget medians span
**16.483–26.159 ms**; the largest ordinary
retarget is **42.372 ms**.
Initial publication and observation arms remain separate. Across all successful
selection requests there are four initial publications, 64 retargets and 16
unchanged selections. The latter are between fixed jobs or before the failure
test, not controls under the concurrent BusyBox load.
[All scopes and kinds](catalog-cohort-request-kinds.csv), [summary](catalog-cohort-summary.csv), [all requests](catalog-cohort-requests.csv).

Cold load durations include ELF/BTF processing, verification, JIT and loader
work. Publication timers include request transport and kernel grace waits.
Neither measures isolated verifier time or time with CPUs stopped.
[Every load](catalog-cohort-loads.csv), [load distributions](catalog-cohort-load-summary.csv).
BusyBox runs concurrently with the 12 loaded requests per compiled boot;
later fixed jobs follow publication. A heartbeat retains gaps both overlapping
and outside request intervals, with no dropped outliers.
The requested heartbeat period is 1 ms but actual median gaps are about
4 ms. Ordinary overlapping gaps reach 13.461 ms; ordinary outside-switch gaps
reach 21.108 ms compiled and 29.752 ms native. The all-arm maximum is
40.573 ms in observed native Linux, outside switches. These outliers are
retained. [Gaps](catalog-cohort-disruption.csv). Temporal overlap is not causal
attribution or a finite maximum-disruption guarantee.

All 2,256 compiled-target/native-prefix observations match. Stale requests
refuse and preserve the selected version. An intentionally signaled sleeping
workload triggers existing explicit recovery, all 282 native entries are
restored, and BusyBox succeeds. Old graphs remain resident for suspended
frames; restoring entry bindings does not prove frame drain, reclamation,
whole-call epoch consistency, effect undo or layout migration. Immutable
compiled internal calls keep their bindings until callers are re-emitted.
[Safety scope](../safety/catalog-cohort-analysis.md).

Raw: `results/ev-eval-20261016-34/`, eight real KVM boots. Same-body switches are controls,
not a new policy or measured usefulness benefit.
[Image/method](../overhead/catalog-cohort-analysis.md).
