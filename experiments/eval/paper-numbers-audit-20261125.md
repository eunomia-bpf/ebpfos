# numbers.tex audit: every value reached from a committed record

Question: are the paper's numeric macros still worth what they claim after
weeks of parallel edits, and do their comments name the records that actually
produce them?

Method, per macro: find the record the comment cites, read that record's own
totals, and check the parts sum to the whole. A comment naming a job is a claim
like any other and can go stale. Read-only; no experiment rerun, no rebuild.

## What was checked, and what reproduced

| group | macros | result |
|---|---:|---|
| `\Real*` (final application table, includes `\RealBuild*`) | 47 | all reproduce from `nginx-1950`, `postgres-1951`, `redis-1952` pairs, meminfo, and `compilation-2094` summary |
| `\Quiet*` | 24 | compile/library from job 1629; nginx/pg/redis from the cohorts this workstream ran |
| `\Site*` | 24 | all consistent; the OOM count is 7 children + the tracer; 12 numerical checks |
| `\Rule*` | 9 | 102 transactions (all rc 0), 6 arms, load 8.25–11.01, six rates |
| `\Option*` | 9 | recomputed independently from `combinations.csv`; 2089 + 9 = 2098 |
| `\Ros*` | 16 | all from `ros2-scoped-20261123`; AoT genuinely returned 9 of 10 targets |
| R-ladder (`\Rone`–`\Rfour`) | 34 | verified + trusted = compiled on every rung |
| `\Loader*` (24; 3 are control counts) | 24 | 59 (subset), 146 and 18 re-run today, all pass; the 18 cohort counts match their reports and sum correctly (10+16+2+8 = 36 reports, 8+8+4+0 = 20 discharged, 92+152+16+80 = 340 open) |
| `\Case*` | 55 | view 1368/2218 and compile-arms 4 verified; others cite retired readers |
| `\Mten*` | 11 | 4 verified (16 phases, 12+4, 3 s delay); 7 cite a retired reader |

Three defects found, all fixed:

1. **A real LaTeX defect of this workstream's own making**: nine macros were named
   `\Ext4Switch…` and `\Ext4Upstream…`. A TeX control word is letters only, so
   `\Ext4UpstreamHttpThroughput` parses as `\Ext` followed by the text
   `4UpstreamHttpThroughput`, and the paper would not have compiled. Renamed to
   `\ExtSwitch*` and `\ExtUpstream*` (a4da5ff5e2).
2. `\SiteControls{119}` cited job 1184, which recorded 107 rows; 119 is the
   current set in `site-controls-20/-21/-22`, all pass. Comment corrected
   (41e13ceea4).
3. `\SiteSelfControls{2098}`'s comment read "self2188"; 2188 is the number of
   original self-comparisons, 2098 the accepted subset. Comment disambiguated
   (24bdbbf867).

No macro's **value** was wrong.

## Identities that hold, and must not be "corrected"

- `\OptionComplete{} + \OptionOverflow{} = \OptionSample{}` (2,089 + 9 = 2,098).
- `\OptionA…E` are not mutually exclusive, so they carry no sum-to-total
  relation; each is a union count over overlapping programs.
- On every rung, `Verified + Trusted = Compiled` exactly; `Running = Compiled − 1`
  and `Native` is its own column, not a third accounting class, so the apparent
  "+1" is correct.
- `\RosNativeTargets{} + \RosAotTargets{} = \RosTargetMatches` (10 + 9 = 19),
  and AoT's 9 is real: one AoT arm returned position `[0.0]`.
- `\MtenReturnPhases{} + \MtenRetainedPhases{} = \MtenPhases` (12 + 4 = 16).
- `\SiteLegitimateAccepted{} = 10 changed + 2 original self-pairs`,
  `\SiteLegitimateRejected{} = 9 stock refusals + 2 protocol findings`,
  `\SiteLegitimateComparisons{} = 14 Native + 14 AOT`.
- `\SiteRealOOMKills{} = 8` is seven direct children plus the tracer process.

## Gaps, stated rather than papered over

- `\MtenPublishMedian`, `\MtenDetachMedian`, `\MtenAppGapMax`,
  `\MtenIdsPresent/Absent`, `\MtenReturnedBytes`, `\MtenFinalArea` come from
  reader 1923 on job 1812, and job 1923 is no longer in the queue store, so
  they cannot be re-derived here. Note that 24,576 also appears for the older
  21-phase cohort, so it is not independent evidence for the 16-phase row.
- `\CaseOps*` throughput and tail values, `\CaseWine*` and `\CaseRequest*`
  cite reader jobs that have likewise retired; their min/max pairs are ordered
  correctly and nothing in the records contradicts them.
- Six macros are currently unused in the sections (`\CaseAcceptedChanged`,
  `\CaseMapPublications`, `\CasePgFailed`, `\CaseRejectedChanged`,
  `\RoneTrusted`, `\RthreeLiveShare`). Harmless, but they are dead weight.

## Limit

This is an audit of internal consistency and provenance, not a re-measurement.
A macro reproducing from its record proves the paper matches the record; it does
not prove the record was right.