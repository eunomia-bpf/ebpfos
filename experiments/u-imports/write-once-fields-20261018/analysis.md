# Write-once field inference

The new scoped attempt starts at 2026-10-18 10:52:36 UTC and ends at
16:52:36 UTC. The preceding mutable-field time box failed; its result is
unchanged. This attempt considers only fields whose initialization and every
writer are closed before publication, including aliases, assembly, native
writers and replacement. Read facts remain disabled until that proof closes.

Raw work and diagnostics: `results/u-write-once-fields-20261018/`. No compiler
change, KVM run, newly verified function or in-place replacement is claimed at
this starting checkpoint. The existing common source/list pipeline will carry
any justified facts into verification and named linking; no whole-image
compilation or admission batch will run in this lane.
