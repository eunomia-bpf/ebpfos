# Ordinary costs of the new one-user policy

Two ordinary native/compiled pairs retain native2,048/2,102ns, unchanged
compiled2,109/2,227ns and revised885/957ns per protection pair. The benefit
is57.0–58.0% against the unchanged compiled predicate. The revised decision
avoids downstream merges; it is not a semantics-preserving compiler speedup.
Raw: `results/ev-eval-20261016-12/ordinary/`.
[All368 fixed jobs](single-user-workloads.csv),
[ordinary and instrumented memory summaries](../usefulness/single-user-benefit.csv).

The compiled condition reads mm_users before allowing a deferral. The
revision deliberately uses original merge decisions in the threaded cases,
where timings still vary. Its repeated metadata result is stronger than any
claim of concurrent speedup. Counter-on comparisons against the previous
policy and the observed decision-class run remain separately labeled.
No observer overhead is subtracted and those durations are not ordinary
native overhead estimates.

The earlier native30ns /unchanged30–40ns per-call medians used a different,
input-grouped observer. They do not price this new predicate or its added
read. Current observer spans lack a separate native/new input-matched pair;
no new clean per-call excess is claimed. The latest whole267-entry end-to-end
costs remain the preceding experiment. Same Linux7.1.8/Clang18.1.3 matching
image and inherited subprogram-cap limitations; no verifier budget change.
