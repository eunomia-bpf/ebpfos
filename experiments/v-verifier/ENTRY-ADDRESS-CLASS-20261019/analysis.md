| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Preserve scalar address words through packet entry restoration; all73 remaining root-call argument refusals | Advanced41, entry admissions/newly linked41, lost0; body admissions73→73 | Separate-native BusyBox output matches in both repaired runs; second run observes665 compiled `copy_from_kernel_nofault_allowed` calls |

Raw: `results/v-entry-callers-20261019/`. [Functions/check costs](functions.csv), [summary](summary.csv), [WK/RT group](selection.csv). Matched baseline links0/73; both repaired runs link41, switch41→0→41→0, check205 entry-byte states and restore all41. Frozen WK historical linked union3624→3665; scheduler linked in place297/827 unchanged. This is a distinct-name union. WK owns the next full-image readback;body admission gains0.

Apply landed U beff0a7e0/P b927f8734: only `arg-packets.so` differs. All43 [dependencies](compiler-dependencies.csv) match the verified build;all73 inputs, writer tables and complete-body ELFs match. Physical address-word slots remain integers at entry;memory reads retain their existing checkers. No new pointer authority,extent,hint,adapter,per-CPU or verifier change;inherited million-instruction/2048-subprogram image limits unchanged.32 names still refuse.

Across69 generated entry components,NULL guards26→42(18 added/two removed);the46 offered entries have24→38 guards and2059→2156 BPF slots. Per-function counts above;cycles unmeasured. [Both repaired run](after/live/readback.csv) [readbacks](readback/live/readback.csv) have one native/five compiled windows with identical425-byte output ([all windows](differential.csv)). First16 sampled functions are cold;next16 include665 observed predicate calls across the active lifecycle. Individual input/result comparisons remain unmeasured. Existing Linux callers and shared RT pipeline;no per-function fixture.

After e4b78e2ee was pushed,retired the owned build and compressed raw outputs;[counts](retirement.csv). No canonical input removed.
