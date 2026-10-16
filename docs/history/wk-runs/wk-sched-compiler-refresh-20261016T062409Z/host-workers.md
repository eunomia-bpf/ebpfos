# Four host workers for the next827-function refresh

The active062409Z cut keeps two compilation workers and four load-object preparation workers. Its next serialized827-function refresh uses four of each, through explicit module-controller CLI arguments. Four-CPU/4-GiB guests, verifier limits, selected functions, actual units and content-addressed stage/verdict keys remain unchanged. This schedules existing independent host work; no new batch, verifier change or admission credit. [Resource/configuration readback](host-workers.csv).

The actual host reports31GiB total memory and the CSV records available memory/current cgroup use. Ten serial-follow-up controls and eleven reporting controls pass; the real CLI exposes both worker arguments. The replacement observer starts only after these source/docs/extracts are pushed, and still waits for the active result's audited publication and unit retirement. No active compilation is restarted. A cycle below one hour remains a measurement goal, not a measured speedup from this pending change.

Raw: results/wk-sched-compiler-refresh-20261016T062409Z/host-workers/ stores the actual resource readback and compressed source recipes. The existing whole-image, BusyBox and one-shot VFS runs keep their own pins/settings. The next selected compiler coalesces committed P/U/SC changes as before.

After exact source/analysis/CSV push, replaced only idle observer398052 with477031. Active master398048 was not restarted; the new observer will launch four host compile workers after audited result retirement.
