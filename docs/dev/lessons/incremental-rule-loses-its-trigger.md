# A FORCE target hides the incrementality a stage already has

## Symptom

One changed definition cost over 55 minutes before export and boot: `native`
took 269 s, and the `units` stage was still lowering units an hour in, on 16
workers. The per-unit work looked like a defect in the lowering.

## Cause

`tools/aot/units.mk` is incremental: `$(T)/src/index.json` depends on the
linked IR, the module list and the units tool, and `stages.mk` gives every
unit one edge per stage, each watching only its previous bitcode and its own
plugin.

`tools/aot/tree.mk` then declared the same output as

    $(T)/units/compilation.json: FORCE $(T)/features.stamp $(IN)/native-readers.bc
    	$(UNITS) extract
    	$(UNITS) -j$(JOBS) all

`FORCE` made the recipe run on every invocation, and the recipe ran
`units extract` unconditionally, so `extract_units` rewrote the rule set for
all 31,289 units before any unit was considered. The incrementality existed
and could never be reached.

## Fix and rule

Declare the real inputs (`38d17dd0c3`): the linked IR the kernel edit changes
is the trigger, and `make` then decides both the extract and each unit's
stages. Before concluding that a stage is slow, run `make -n` on it and check
that its recipe is not a `FORCE` or phony target: a phony target whose output
is a file with real inputs hides the dependency graph behind the recipe.

The converse failed on 2026-11-12: extraction added units after `SOURCES` and
`RESULTS` had already expanded. Collection then requested a new unit's
`result.json` that the current make graph had never scheduled. The converse
appeared in filesystems job1894 on November21: extraction retired sources while
the parsed result list still requested their old files (`0_10360.bc` was the
first missing prerequisite). `stages.mk` already depended on the extraction
index, but its generic rules stayed byte-identical and retained their time, so
GNU make did not restart parsing. Second expansion alone did not repair this:
focused job1895 still collected an added unit before its result existed. Put
the active source list in the generated make graph itself and derive the
collection's prerequisites from it. A source-set change then changes the
include's bytes and makes GNU make restart; equal graphs retain their times.
The existing focused make control uses the production graph generator while
real extraction adds and retires a definition in the same invocation;
surviving results keep their times. No forced timestamp or deleted build
product is needed.

The November15 retained-operation binding repair similarly needs the type
graph's dependency, rather than every byte of the Native ELF. The existing
native.btf stamp derives it from that ELF and keeps its time when equal.
Using that fact for target resolution preserves the repair for old module
numbering while avoiding another whole-corpus binding emission after a
verifier-only relink with identical BTF. The existing preparation recipe is
also exposed as verified-package so queue jobs can complete it independently
of the Native/export-driver stage; verified-inputs calls the same recipe.

The November 19 one-entry conversion exposed a mixed-goal variant. Its
retained-input mode required every requested goal to be a retained alias;
adding `sync` beside `verified-package` selected the normal compilation.json
producer and unexpectedly reached Native/features/units work. Source demand
now follows the ordinary Source stage requests, while retained readers can
share an entry with helper goals. The existing real-make fixture covers both
that mixed reader and an explicitly stale normal Source stage. Its first
normal-stage assertion was wrong because all producer inputs were marked
old; forcing work in that intercepted fixture corrected the test. Fresh
normal image/census/live previews remain byte-identical. The
[follow-up report](../../../experiments/testclean/retained-mixed-entry-20261119.json)
keeps both failures, the passing host control and the actual compiler-fixture
scope; these are not new kernel/image executions.

The November 15 missing-symbol refresh exposes a retained-manifest case rather
than a broken make edge. Job 732 refreshed the entire observed class through
the existing root/provider target. All 18 remaining infrastructure roots had
moved to `src/removed/`, while `units/compilation.json` still named their old
lowered definitions. For example, retired `0_30867` / `t_show.9341` kept
`.str.36.31902`; the current extraction index named `0_33040` / `t_show.9342`,
and Native defined `.str.36.31906`. An existing result target cannot regenerate
a source the extraction already retired. The normal make dry-run correctly
scheduled the tail for roots whose current source still existed. Finish the
current canonical unit graph and its existing collection before packaging a
current-configuration census; preserve the retired data rather than aliasing
suffixes or screening individual function names. The generated verdicts and
scope are in the [KOPS report](../../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md#current-missing-symbol-class-refresh-job-732).
