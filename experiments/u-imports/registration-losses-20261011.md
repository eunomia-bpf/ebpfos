# U: four registration regressions recovered

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Register exact-width locked operations once in the common hook, retaining the original context filter | **4/4 recovered in WK `115921Z`**, own-body and closure: `native_calibrate_tsc`, `speculation_ctrl_update_tif`, `rfds_apply_mitigation`, `tsa_apply_mitigation`. | **1,024/1,024** fresh LOCK AND/OR8/16 source-family records match separate native Linux: all 64 bytes and return values. |

[WK's completed comparison](../../archive/history/wk-runs/wk-20261011T115921Z-completed-name-delta.md)
reports **+18 own admissions / 0 new losses**. [Four-case extract](registration-losses-20261011-wk.csv)
matches its named delta and raw global-subprogram verdicts under
`results/wk-20261011T115921Z/`. This is measured regression recovery in a
mixed compiler/image context, not isolated rule attribution. That image has
known qualified-global safety counterexamples; the containing WK run for the
subsequent strict L1 repair is pending. The older `init_cea_offsets` and
`nr_processes` scalar-delta regressions remain rejected.

WK `081925Z` lost these four at `locked_or8` registration before body checks.
The already-pushed kernel **743b4ca42** repairs duplicate hook registration;
this control uses **c6e040983**, fresh descriptor IDs and the exact frozen WK
compiler recipe. Each real canonical body passes its independent global check
(185/51/44/84 processed instructions); none of these four source entries executes.
No verifier limit, permission, memory representation or annotation changes (**+0**).
The instruction-family differential uses initialized private data, not live
mitigation state; it does not prove concurrency or source-closure completion.
Raw `results/u-registration-losses-20261011/` is compressed and retained.
The first final summary assertion counted its CSV header; saved-output parsing
corrected that count without another build or KVM run.

[Every body/message](registration-losses-20261011-selected.csv),
[baseline failures](registration-losses-20261011-baseline.csv),
[differential](registration-losses-20261011-differential.csv),
[identities](registration-losses-20261011-identities.csv),
[attempts](registration-losses-20261011-attempts.csv).
