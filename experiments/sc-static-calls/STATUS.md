# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode register-state effects and balanced flag saves under the native stack contract | 0 credited; next WK full run pending | Both compiler suites, canonical LLVM verification and merged product build pass; KVM pending |

Possible callback writes: **33,354 → 31,781**. The rule removes **1,145**
ordering/state markers and classifies **428** temporary flag writes,
changing effects in **553 functions / 87 CORE members**. Flag saves require
an unchanged stack pointer, full-width matching pop, no stack input, and a
non-naked function with no red zone. Callback writes after the save remain
writes; source instructions and LLVM ordering attributes remain intact.
Expanded controls fail on the baseline and pass with the rule.

Target sets are unchanged: **36 indirect calls lowered / 3,514 unresolved**;
no additional set closes. The [ranked queue](PRIORITY.md) uses WK 191144
and current CORE.md's **2,142** image members. `clocksource.read` remains
first: **1,491 CORE roots / 14,389 image roots**. Unattributed writers keep
it open. Last completed WK: **2,347 admitted / 2,194 closure-complete**;
no gain is attributed until the next full run and KVM differential test.

Raw: `results/sc-machine-flag-effects-20261008.tar.gz`: `summary.json`,
`checks.json`, `assembly-owner-deltas.json`, `data-owner-deltas.json`,
`field-deltas.json`, before/final binding reports, `priority/`, `run.py`,
`compare.py`, compiler controls and baseline failure, initial control
corrections and frame correction, `source.diff`, frozen sources and build logs.
Canonical inputs are referenced without copies.
Baseline: `results/sc-percpu-field-effects-20261008.tar.gz`.
