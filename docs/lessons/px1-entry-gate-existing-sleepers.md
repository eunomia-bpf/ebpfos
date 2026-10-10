# Closing entries excludes new readers but does not drain existing sleepers

Sixteen closed-entry drains over four native workers saw no mixed generation
or completion while closed (127,151 batches). Normal drain reached 10.02 ms;
a deliberately sleeping existing reader retained the old epoch for 97.77 ms.
Evidence: `results/px1-entry-gate-20261010a/console.log.gz`.

A gate addresses new-reader extension of a grace period, but old calls still
need a quiescent point. This native condition-variable gate uses per-batch
accounting and does not establish the zero-cost ordinary-call requirement
in `docs/design.md` Performance, nor a wall-time scheduling bound.
