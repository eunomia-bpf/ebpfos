# Detached whole-image watcher recovery

Raw launch/source/readback: `results/wk-cache/detached-watcher-20261011.json.gz`, `detached-watcher-control-20261011.py.gz`, `detached-watcher-readback-20261011.json.gz`; interrupted baseline: `results/wk-20261011T020435Z/`; successor: `results/wk-20261011T020934Z/`. [CSV extract](wk-detached-watcher-20261011.csv).

The prior directly attached tool session's controller disappeared after a successful assembly phase, without an exit record or whole-image verdicts. No exact signal, transport cause or OOM attribution is established. The completed headline remains 14,198 compiled / 2,958 own-body admitted / 2,737 closure-complete from the audited `002309` round. Its earlier incomplete clock remains separate.

The executed launcher double-forks, starts a separate session and redirects stdin to `/dev/null` and output to the existing compressed-evidence-producing controller's log. The live readback finds PID 2549854, parent PID 1, session/process group 2549853, and the expected file descriptors after the launch command exits. This is evidence of launch detachment at observation time, not a claim that the process can never stop. It is the sole whole-image controller; sixteen compiler/KVM and six preparation workers remain configured. No duplicate controller or scheduler starts.

The successor reuses valid content-addressed cache records with the same canonical IR/BTF/L1 image, while adopting current compiler sources. Its complete compilation/verifier counts and end-to-end clock remain pending. The existing single-plugin request is still queued; it will freeze the actual next completed baseline at the existing sequential boundary. It has no completed timing result. No verifier semantics, limits or compiled callee requirements change.

A later readback again found the detached successor alive with parent PID 1. Its recorded identity matches the last audited canonical IR/BTF/image, confirms the ordered split optimizer pipeline, and gives a loop-plugin hash distinct from the queued replacement. The request remains pending; these startup facts grant no completed timing or new admission.
