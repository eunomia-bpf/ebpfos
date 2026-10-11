# Next single-plugin incremental timing

Raw request/events: `results/wk-cache/next-incremental-timing-request-20261011.json.gz`; executed scheduler: `results/wk-cache/next-incremental-timing-control-20261011.py.gz`; [key data](wk-next-incremental-timing-20261011.csv).

This is a deferred timing request, not a completed experiment. The lightweight scheduler invokes no compiler, source reader or KVM guest. It waits for the sole watcher's next recorded baseline after `wk-20261011T002309Z` with the new `memory-lowering` and `refine` stages. The currently active round still uses its original frozen combined optimizer. Running the one-plugin control immediately after that older round would not measure the split pipeline.

Once the newer snapshot exists, the scheduler places one request in the existing sequential replay slot; it preserves an existing request and stops if the archived replacement changed or equals the baseline. The sole controller consumes the slot only after the baseline's full report and named-body audit complete. This schedules no second whole-image controller. The queued arm freezes that completed baseline's canonical inputs, prepared image, pass lists, every other compiler artifact, verifier image/BTF, configuration and limits, changing only `loop-counts.so` to the same recorded prior-plugin artifact used in the earlier 25.34-minute control.

The intended baseline also adopts the published stable assembly paths and lazy IR/scratch restoration; actual identity and operations must confirm adoption. This is an archived single-plugin diagnostic variant, not an isolated heuristic or a distribution of typical rule changes. Full elapsed time, phase clocks, gains/losses and actual fresh/reused KVM loads will come from the existing replay reporter. No admission, closure delta or few-minute timing is claimed here; the target remains unmet.

Generated control artifacts remain in place for the scheduled replay. Canonical IR, BTF and images are referenced directly and never copied. The request and small CSV are published while deferred; the eventual measured full run requires its own analysis/CSV before retention.
