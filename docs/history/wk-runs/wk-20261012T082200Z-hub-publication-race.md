# Concurrent hub publication completion

Raw: `results/wk-20261012T082200Z/hub-publication-race/`. [CSV extract](wk-20261012T082200Z-hub-publication-race.csv).

The actual watcher records `remote rejected main -> main (failed)` after committing the b6b1bfdd retry report for `results/wk-hubs-20261012T111902737914Z/`. Exact analysis/CSV readback at `origin/main` matches both files despite that push failure. This is publication bookkeeping, not compilation or verification failure. A concurrent push can publish a shared-checkout commit before the original publisher finishes.

The publisher now accepts already-published evidence on a rejected push only when both analysis and CSV match the remote-tracking commit; missing or differing bytes retain the existing failure behavior and raw evidence. Existing bounded lock retries remain. Twenty-three focused host tests pass, including the two remote-data arms. The first control failed because a loop break still reached the return-code failure guard; its retained account distinguishes that implementation error from the corrected run. No new guest execution or verdict is claimed.

The preceding cleanup repair has also completed in the real controller: `results/wk-hubs-20261012T111730562687Z/` retains only two consumed result/comparison files after its analysis/CSV push. Its scoped run reused 13 compile results, 13 prepared objects, and 13 actual prior KVM verdict records, with no new KVM loads and zero six-hub compiled/admitted/closure delta. The full batch remains running, preparation past 21,500/21,577 and full admission/closure pending. Canonical inputs, guest limits, and the queued verified newer L1 image are unchanged.
