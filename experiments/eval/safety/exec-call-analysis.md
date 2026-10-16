# Finite application checks pass with plain and corrected observed execution

All 12 KVM guests pass 120 fixed jobs: eight primary guests plus four retained
initial observer diagnostics. Together they complete 14,745,600 measured and
3,686,400 warm-up updates, 18,900 fork/COW checks, 5,400 protection/guard probes
and 900 allocation frees. All probes receive SIGSEGV. Data matches the shadow,
child writes leave parent data intact, and free leaves selected user pages
unmapped and VmLck zero. The eight primary guests supply 80 jobs, 9,830,400
measured/2,457,600 warm-up updates, 12,600 COW checks, 3,600 probes and 600 frees.
[Completions](exec-call-completions.csv), [checks](exec-call-checks.csv),
[all probes](exec-call-access.csv), [resources](../usefulness/exec-call-workers.csv).

Primary compiled guests reject four cold actual faulty memory bodies and
24 active attempts; initial diagnostic guests add two cold and 12 active
attempts. Active refusals are EACCES with `R1 invalid mem access 'scalar'`,
after 9 processed instructions. A small constant-address probe is separately
rejected. Healthy bodies freshly admit. [Admissions](exec-call-admissions.csv),
[all active refusals](exec-call-refusals.csv). Primary post-refusal commands
complete 3,932,160 measured updates, 983,040 warm-up updates and 5,040 COW checks
before another successful publication. Each command uses a fresh worker group.
[Work order](../switching/exec-call-refusal-work-order.csv).

This run's observer covers fixed phase only, so it supplies no new per-refusal
entry-call delta; the earlier [counted execution after refusal](exec-analysis.md)
remains separate. Admission occurs between commands, not during a measured
worker batch. No separate admission begin/end timestamps are exported. Primary
entry-byte checks total 40; all 12 guests total 60. Stale publication is refused.
Forced sleeping-workload failure restores code; primary fresh groups then pass
655,360 measured updates. No faulty body executes.

Finite data/COW/fault/free checks do not establish whole-kernel security,
ownership/lifetime, physical reclamation or an inverse for old effects. Earlier
[ENOMEM after code rollback](../usefulness/single-user-analysis.md) remains.
The observer-width correction changes no kernel body or verifier rule.
Raw: `results/ev-eval-20261016-32/`. [Setup](../overhead/exec-call-analysis.md).
