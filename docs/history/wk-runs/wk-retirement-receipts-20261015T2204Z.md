# Retired scoped artifacts and repeated receipts

Removed the pushed BusyBox200434Z raw `objects`, `units`, `load-objects`, its complete `.build` tree and controller script after `ec4d83996`; the next BusyBox/scheduler checks and sole whole-image batch remain active. [Exact removed paths](wk-retirement-receipts-20261015T2204Z.csv). Retained tables, admitted/diagnostic source ZIPs and physical readback receipts remain available for active comparisons.

The scheduler observer reports four generated-directory removals, then its serial launcher calls retirement again and overwrites the receipt with an empty `removed` list. Do not reconstruct an exact historical list from that empty receipt. The helper now preserves prior recorded removals across repeated successful retirement calls while requiring the exact current pushed evidence on every call. This changes no deletion eligibility, compiler or verifier behavior; it prevents loss of the cleanup record.

All29 existing scoped-publisher controls pass, including a second call after all generated paths are already absent; the recorded removal list and evidence remain identical. The actual two receipts, scheduler stdout, fixed helper, reader and test output are compressed under `results/wk-20261015T143402Z/retirement-receipt-readback/`. This host readback adds no compiler or KVM call and does not invent freed-byte counts.

Removed the pushed205136Z parent build view and its two frozen controller scripts after confirming no active reader; original scripts/parent log are compressed beside the receipt. The newer215253Z observer and compiler keep their own scripts/image view, while raw comparison/source ZIPs remain.
