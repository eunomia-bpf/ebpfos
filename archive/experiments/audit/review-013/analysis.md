# REVIEW-013

## Question
Can measurement cadence use only completed rows in the current implementation schedule, including completed substeps of an open parent?

## Setup
`measure.main` now takes completion events only from `docs/implementation.md`. Its existing reader accepts schedule identifiers containing hyphens. Completion declarations and their evidence were moved from current recipe files into Done rows in that schedule; recipe copies and their duplicate cadence documentation were removed. Historical measurement receipts remain historical records.

The existing cadence unit control was extended to show that a recipe-only declaration cannot trigger an attempt, while adding a completed schedule substep permits one attempt. Its measurement body is mocked. The actual completion reader also ran in a KVM guest on the retained IMAGE kernel, with 2 GiB and Python 3.12.

## Results
| Check | Result |
| --- | --- |
| Recipe declaration ignored by cadence | Pass |
| Completed schedule substep permits one attempt | Pass |
| Actual completion reader in KVM | Pass |

## Limits
No measurement command or coverage report was run. This changes completion-event intake only; the six measurement definitions and daily cadence remain unchanged. An initial diagnostic guest lacked a Python import dependency; the complete dependency set was staged and the corrected guest passed.

## Conclusion
The implementation schedule is the single source for completed-work events used by MEASURE.
