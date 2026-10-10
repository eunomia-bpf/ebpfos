# Guarded pointer effects — 2026-10-09

Saved host run: `results/sc-guarded-pointer-effects-20261009.tar.gz`, compared with the fixed-dependency `dac96437` rule using canonical IR/BTF. This review ran no compiler or guest.

| Rule / scope | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Guarded native pointer/effect analysis | Unmeasured; original WK acceptance pending | Host suites pass, retaining callback overlays and unknown values; ambiguous, changed, erased, crossing and overrunning cases are refused. |
| Complete zero clears | Unmeasured; no new CORE clears or copies | New complete producers recorded; partial/nonzero/unknown/overrunning clears publish no partial producer. |
| Global-effect comparison | Unmeasured; no callback fields closed | Removed and added effects both retained in CSV, including a new unknown scope; unresolved indirect calls remain. KVM differential: not run. |

[Saved CSV pages](INDEX.md) show source/tool observations, baseline/candidate effect summaries, actual call/target/dispatch projections, suite results, commands and rejection diagnostics. Each adjacent page remains linked in this run’s index entry. The leading `struct clocksource.read` ranking is historical WK/CORE `061904`, not today’s admission. Reported static bindings do not establish execution or whole-kernel closure.

Saved missing-file failures (`before-assembly.json`) and static-call open/field-selection rejection logs remain evidence. Unknown writes/values are rejected by completeness analysis; source copies preserve only known global spans, mappings/prototypes are not guessed, and unsupported cases stay open. Host success tokens and artifact/ELF classifications do not substitute for stock admission or a workload oracle. Missing invocation/outcome evidence remains missing; identities are only those saved in CSV. Whole-kernel boot, interleavings and semantic equivalence are unproved.

CSV observations are unchanged. Prior reader corrections remain in Git history. Streamed log repetitions retain counts and first/last source coordinates, without repetition ordering. No canonical IR/BTF/images or objects were copied.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `9130a5a3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
