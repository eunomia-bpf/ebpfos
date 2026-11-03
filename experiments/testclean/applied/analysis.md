# Applying the approved host-test keep set

## Question and setup

Apply the October 31 TESTCLEAN-KEEP approval without weakening retained tests,
while preserving real KVM function checks and concurrent lanes' drafts. The
operator explicitly resumed this cleanup on November 3. Work runs in the shared
`main` checkout, using `/workspaces/.agent-state/full-test/venv/bin/python`.
No compiler, verifier, JIT, kernel image or runtime mechanism is changed.

## Selection and deletion

The original 270 keep entries all resolved against current code; all 206 pytest
node IDs were present in the baseline collection of 2,483 host items. Seven
approved direct lit wrappers duplicated pytest discovery of the same seven
single-test modules. Their keep rows now name the original pytest functions and
the wrappers are deleted. This preserves the same 270 behaviors as 213 pytest
items and 57 lit cases, without adding a collection filter. Non-selected
parameter combinations were physically removed; retained functions' bodies,
arguments and assertions match the pre-edit snapshots.

Unselected test functions, modules and lit cases were deleted. The lit registry
contains only the 47 retained compiler CLI helpers. Imported KVM fixtures and
helpers remain; unused definitions/imports and 11 unit-only C/C++ source fixtures
were removed. Seven ambiguous source producers used for externally prepared KVM
inputs remain. Independent review caught and corrected a helper-class pruning
mistake and the seven duplicate lit entrypoints before publication.

Thirty host tests containing other lanes' existing uncommitted edits or new
files remain in place, unchanged. A further concurrently added non-keep census
case was removed only after its exact function was committed by its owner.
The final shared-tree budget is therefore 243 pytest items plus 57 lit cases,
300 total. The original approved list remains 270 behaviors; the extra 30 are
active drafts, not additional TESTCUT-authored tests.

## Validation

The commands and outcomes are recorded in `results.csv`; raw logs and JUnit are
under `results/testcut-applied/`. Host and lit execution run serially under the
existing Makefile lock. Existing backend and native encoder paths from the
call-boundary configuration are supplied for the native ABI checks. Four
component-epoch cases still require external prepared current/legacy libraries
and objects (`RT_COMPONENT_EPOCH_INPUTS`); they remain unchanged and are reported
as skips, not passes.

All 24 marked KVM function checks collect, including rung A/B, call boundary,
runtime publication/rollback and per-scope checks. No KVM workload is rerun by
this cleanup, and `/workspaces/.agent-state/full-test/functions.md` retains the
actual workload verdicts. Host diagnostics and collection establish no new
compiler/load, boot, publication, rollback or performance result. Initial guest
collection saw one transient hub enum diagnostic absent already from the saved
pre-edit source and subsequent HEAD; TESTCUT did not remove its function.

The first in-progress layout run passed 230 host cases, skipped seven, and passed
57 lit cases; its seven unresolved lit entries were the removed duplicate
wrappers already queued before migration. That intermediate result is retained
under `results/testcut-applied/diagnostic/` and is superseded by the final run.

## Conclusion and next work

The approved selection is applied physically, the shared host budget reaches
300, and KVM checks and their prepared-input dependencies are preserved. Future
lane tests must replace an existing host behavior under the repository rule;
the remaining 30 drafts stay with their owners. Real functional progress remains
the existing rung and runtime/live checks, with their current incomplete/failing
results unchanged by this cleanup.
