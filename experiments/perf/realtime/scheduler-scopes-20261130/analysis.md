# Per-scope NEXT_BUDDY decisions

Question: can nginx use the feature-on deciding function while PostgreSQL
uses the default in one boot, with both global settings reported beside it?
The preceding proposal-1875 concurrent-build result is published separately.

Source rationale and upstream numbers are recorded in the case-2
scope-1875-analysis.md scheduler section. This uses the existing nginx and
PostgreSQL applications. All three phases run both workloads concurrently,
with the same scale-1 read-only PostgreSQL database, 250 clients/four client
threads, nginx 200 connections/four threads, five-second warmup and
20-second timed window. One four-vCPU/8192-MiB guest, one cohort.

The frozen source has NEXT_BUDDY=false, CONFIG_SCHED_DEBUG/DEBUG_FS unset.
The global-on arm therefore publishes the same single feature-on function
globally through the existing publisher; the default arm uses the existing
function. The split arm publishes that component for nginx's cgroup only.
This varies function bodies, without requiring a new image or debugfs.
The replacement deletes just the feature predicate; the remaining deciding
function, eligibility logic, helpers and data structures are unchanged.

Producer 2932/trial1796037557483400712 completes with return 0 in
16.554 s queue interval, peak PSS 501314560 B, one entry and one
134760-byte object. No image or guest is built by this component producer.
All six application observations remain pending.
Publication tier is reported from actual loaded_programs/execution_tier;
a trusted load establishes execution isolation, not verification. No result
selection predicate, quiet-host requirement or unchanged rerun is added.

The coordinator relocated the shared runner to tools/eval/workloads/realtime.py
with the prior experiment path retained as a symlink. This step extends that
same canonical module; it does not create a second runner. Host preparation
parses four generated shells and resolves 738 staged application/component
files. PostgreSQL max_connections=300 supports the requested 250 clients;
other server settings and workload commands remain the same across phases.
