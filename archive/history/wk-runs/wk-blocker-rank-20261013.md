# Admitted bodies retained missing closure blockers

Raw: `results/wk-blocker-rank-20261013/`. [CSV extract](wk-blocker-rank-20261013.csv).

A host readback of completed `wk-20261012T163930Z` finds 27 original
functions with named own-body admission and an uncompiled original or external
source dependency. The old blocker publisher skipped every admitted body,
although these functions were not closure-complete. The retained comparison
flags and source graph supply this observation; auxiliary compile flags and
old load diagnostics are not reconstructed.

The publisher now ranks missing dependencies for every compiled function.
Named admissions remain admitted; the cause partition still covers unsuccessful
own bodies. The independent completed-run audit checks the expanded blocker
population. On the selected 27 affected roots, the old publisher
returns zero dependency rows; the correction returns 1358, with each
count independently reproduced by direct graph traversal. These are overlapping
source dependency contributions, not new verifier verdicts or admission gains.
The compact extract lists all affected original names and the top 25 omitted
contributions; `readback.json.gz` retains the complete contribution table.

The new regression fails against the committed old reporter: its missing callee
has one caller instead of two. 91 host controls pass after repair, including
native-edge satisfaction and preservation of the admitted caller's verdict.
The baseline flags remain 18309 compiled / 3184
own-body admitted / 2872 closure-complete. No compiler or
KVM run is added. The current eleven-import whole run continues unchanged and
will reload the corrected reporter at its joined boundary; its final counts and
BusyBox line remain pending. Compressed before/after sources, test logs and
calculation are retained until this analysis and extract are pushed.
