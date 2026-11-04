# Coalesced compiler follow-up

Queued the next scheduler cut after `205136Z` completes, its source-kind report is refreshed, all analyses/CSVs are pushed and generated intermediates retire. Requested compiler `0dc11ac3a1ee64537151e52ed9786ba19658f722` includes SC's `94b41df9d` checked callback-field alternative fix; newer committed compiler changes coalesce at launch. It keeps the already verified coherent image `fd393fbf0154c01d2fba5e8945fc1ae13d10e62cbd9a71c13856d7a1a93af8b3`, canonical inputs, four CPUs/4,096MiB and unchanged limits. [Queue record](queued-followup.csv).

This waiter starts no compiler or guest yet. It waits on the existing report/retirement observer PID3922760, then uses the normal serialized scheduler launcher and P9 stage/verdict caches. There is one active scheduler cut and one queued successor, alongside the existing full/BusyBox batches. The registry/bootstrap metadata is reused from WK’s coherent-image handoff; no fresh registration boot is claimed by this waiter. The complete827-root cut remains the measurement; new source checks supply no predicted admission gain or replacement credit.

Raw plan, actual PID and wrapper: `results/wk-sched-compiler-refresh-20261015T205136Z/compiler-followup/`. The passive reporting observer's own behavior and45 host controls are in [reporting scope recovery](../wk-reporting-scope-recovery-20261015T2119Z.md).

Removed the pushed194939Z build’s obsolete controller log and image symlink (12288 allocated bytes); the borrowed image and active raw comparison inputs remain.
