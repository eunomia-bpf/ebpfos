# R8 diagnostic collection repair

R8 report1960 retained recv/send normal-control EACCES and truncated verbose
ENOSPC logs. Its parallel stderr cannot attribute both terminal diagnostics.
Commit ea5286053e added per-load capture of the unchanged exporter's existing
log at syscall exit. Review found that its local `level` assignment also
overwrote the requested verbose level for subsequent diagnostic loads;
362e80e2ae gives the exporter observation a separate variable. No exporter
input, verdict, kernel, verifier budget or application setting changes.

Run the existing standalone replay once on the same r8 producer1959 objects,
using r8-site-config.json and a fresh raw report path
`raw/redis-tcp-buffer-controls-sites-20261127`. Keep each load's ordinary
control diagnostic separately from its verbose diagnostic. This is an
untimed diagnostic for the named collection defect, not a repeated timed
cohort, new component build, publication or execution. All1960 evidence stays.
The original and changed roots keep the existing 6GiB/4CPU/4workers/60s
report settings. Do not infer per-root failures from interleaved stderr.

Report1963 completed0. All six diagnostic attempts retained log_level15;
the unchanged exporter retained its own level4. Its separate ordinary logs
attribute receive-13 to map-end access (22640/22640/1;83558 processed) and
send-13 to unbounded R5 (57657 processed). Close verifies2755; all original
controls verify. I/O verbose attempts remain ENOSPC/truncated, and all
changed site reports reject. No publication, entry observation or timing.
