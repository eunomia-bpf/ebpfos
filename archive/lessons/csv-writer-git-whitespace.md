# Default CSV line endings failed the Git whitespace check

WK's [October 15 walk-interface readback/CSV](../history/wk-runs/wk-walk-admission-regressions-20261015.md)
repeats default CRLF in its five-record extract and a 27-record image handoff.
The shared publisher stops at its staged whitespace check before committing.
Explicit LF preserves every parsed field; initial extracts, refusal and
`publication-lf-repair.json.gz` remain under the cited compressed readback.
Check staged new files as well as tracked worktree diffs: the latter omitted
these newly created CSVs and did not expose their line endings.
The October 26 [256-object verification
wave](../../experiments/archive/wk/wk-ready-verification-20261026-wave02/analysis.md) repeats this
at the batched publisher: default writer CRLF stops the dependent commit. Explicit LF
preserves all parsed cells in the four extracts.
`results/wk-ready-verification-20261026-wave02/publication-format.json.gz` records the
comparison; reconstructed CRLF forms and a reproduced whitespace refusal remain
alongside it. The first terminal diagnostic was not retained as a file. The successful
commit follows 30m29s after the previous STATUS commit; compiler and KVM results do not
change.

V's [October 11 KOperation reader report/CSV](../../experiments/v-verifier/KOPERATION-READ-BOUNDS-20261011.md)
repeated the default CSV terminator error. The staged whitespace check stopped
the dependent commit. Normalizing the 27 data rows to LF preserves every parsed
field; `publication/initial-CRLF-check.log` and `LF-repair.json` remain in
`results/v-koperation-readers-20261011.tar.gz`. No compiler or KVM result changed.

Valid CSV formatting can still conflict with repository publication checks. Opening a Python output stream with `newline=''` does not override the CSV writer's default record terminator.

## What happened

The [October 20 pointer-result extract/CSV](../experiments/p-asm-files/pointer-results-20261020/analysis.md) repeats default CRLF in 1,143 rows. Worktree checks omit the new untracked CSV; the owned staged check stops the commit without changing foreign staging. Explicit writer LF terminators preserve every parsed field. The refusal summary and parsed-value readback remain in `results/p-pointer-results-20261020/`; compiler and KVM results are unchanged. The [scalar-writer extract/CSV](../experiments/p-asm-files/scalar-object-writers-20261020/analysis.md) repeats this on 607 records; LF preserves every parsed cell. Its reconstructed refusal and value comparison remain in `results/p-scalar-object-writers-20261020/publication-normalization.json` and `publication-reproduced-check.log.gz`; no compiler or KVM result changes.

On 2026-10-10 [47979988](https://github.com/eunomia-bpf/ebpfos/commit/47979988) recorded the failure and preserved-value correction below.

While publishing the [POSIX timer prototype](../../experiments/proto/archive/runtime/posix-timer-pending/analysis.md),
Python's `csv.DictWriter` used its default CRLF record terminator even though
the file was opened with `newline=''`. `git diff --cached --check` flagged
all 37 lines as trailing whitespace. The failed check is retained in
`results/px1-posix-timer-pending-20261010a/csv-crlf-check.log.gz`; the
committed analysis cites that run and its adjacent CSV.

The pre-October lessons workstream encountered the same default on 2026-10-10 while publishing its [940-path reading register](../history/before-2026-10-reading.md). Git flagged 941 CSV lines, including the header; explicit LF reduced 182,386 bytes to 181,445 with identical parsed records. The compressed diagnostic linked from that coverage analysis preserves the host publication failure. No experiment or Linux output changed.

The SC [core prototype check](../archive/experiments/sc-static-calls/effect-prerequisites.md) repeated this default in `csv.writer`: all 55 lines failed the staged whitespace check. Re-emitting with an explicit LF terminator preserved all 55 parsed records, including the header. `results/sc-core-prototype-20261010.tar.gz` retains the original CSV, the reproduced Git diagnostic and the parsed-record comparison in `checks.json`. The 54 compiler comparison verdicts remain unchanged; this is a publication repair, with no admission or execution gain.

The [callback read-alternatives extract](../archive/experiments/sc-static-calls/READ-ALTERNATIVES-20261010.md)
repeated the default on seven lines. LF preserves all parsed records;
`results/sc-read-alternatives-20261010.tar.gz` retains `csv-first-crlf.csv`,
the reproduced `csv-whitespace.log` and the comparison in `csv-publication.json`.

The [WK assembly verdict extract](../../experiments/p-asm-files/BATCH.md)
repeated the default on all 121 physical lines (120 bodies plus header).
Its [reader](../../experiments/p-asm-files/wk-verdicts.py) now specifies LF;
re-emitting the committed CSV with the default writer reproduces the CRLF
form. Parsed fields are identical across both forms; only record terminators
change. No new compiler rule, stock load or execution is claimed.

The October 11 [CMOV-access extract](../../experiments/p-asm-files/BATCH.md)
repeated the default on fourteen physical lines. The failed staged check
stopped publication; LF normalization preserves all parsed fields. Raw
`results/p-cmov-access-20261011.tar.gz` retains `initial-key-data.csv` and
`publication-check.json`; the separate compiler and KVM results are unchanged.

## Root cause

The SC [private writing-helper extract](../archive/experiments/sc-static-calls/PRIVATE-WRITER-EFFECTS-20261010.md)
repeated the default `csv.writer` terminator. The staged whitespace check
stopped the commit; an explicit LF terminator preserved all 624 parsed
records. `results/sc-lifted-source-20261010.tar.gz` retains the original CSV,
Git diagnostic and `csv-publication-check.json`. Compiler verdicts and the
324 source-effect changes are unchanged.

Setting `lineterminator='\n'` explicitly produced LF records, reduced the
extract from 3,261 to 3,224 bytes and preserved every parsed field value.
Opening with `newline=''` controls stream translation; it does not select
the CSV writer's record terminator. CRLF was valid CSV, so this was a
publishing-format issue, not an experiment failure.

## Options and trade-offs

Keeping CRLF preserves CSV validity but fails the observed Git whitespace check. Setting the writer's LF terminator is a small local publication fix and preserved every parsed field here. Replacing CSV with an informal text table would require more parsing effort and weaken machine-readable evidence; stripping bytes without comparing parsed records could corrupt quoted data. No choice changes Linux behavior, stock acceptance or runtime performance. The adjacent analysis/extract supports [Design Measurement](../../docs/design.md) and the existing execution-evidence rule.

## Decision and rule location

The prototype's extractor owns the formatting choice. Existing Git and
execution-evidence rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md); no new
repository rule or check is introduced.

## Notice it early

Inspect the writer dialect as well as the stream's newline setting. Run the existing Git whitespace check on the small staged extract, and compare parsed records before and after a formatting repair. Retain the failed check separately from the guest's actual verdict.

## Related lessons

[Timer notification invalidation](timer-lifetime-and-deadlines.md#px1-posix-timer-pending-invalidation), [streaming CSV extraction](streaming-tar-text-wrapper.md), [archive relocation](retained-archive-layout.md#archive-relocation).

## Trailing spaces in copied log fields

The [three-hub core extract](../history/data/p-core-20261009.tar.gz.md)
retained complete verifier and guest lines, including original trailing
spaces. LF record endings alone did not satisfy `git diff --check`: a final
unquoted CSV field still ended the Git line with those spaces. Quoting the
affected records moved the closing quote after the preserved spaces, and
comparing decoded CSV records confirmed identical field values. Its adjacent
CSV retains the publication failure and preserved-value comparison. Trimming
the source fields would have discarded raw text; this formatting repair
changes no compiler, verifier or guest result.

## CSV amendments left displayed totals stale

The October 10 M2 data review found 80 analyses whose displayed extract row/byte totals lagged their adjacent CSVs: 73 had added retention records; seven had recovered evidence. The [null-slot analysis](../history/data/v-source-null-slots-20261008.tar.gz.md) was one of the latter. Its comma-formatted total did not match a repair expression accepting only digits, leaving the summary unchanged after named cells were added. The retirement helper also appended CSV records without updating the displayed totals.

The initial correction refreshed the summaries without changing CSV values, historical outcomes or raw-retention decisions. The operator then requested links and descriptions instead of copied CSV row/byte totals. Reports and the report writer now follow that approach, so later CSV amendments cannot stale a repeated size statement. Neither reporting change supplies new compiler or verifier evidence. This is the same publication-record consistency concern as the line-ending case above, with evidence in the adjacent committed extracts; no new repository gate is introduced.

The generated [bus-master record](../history/data/px3-device-busmaster-completion-20261010-01.md) later repeated CSV row and byte totals by quoting its owner report, even though the writer no longer generated its own totals. The 2026-10-10 correction links context containing those totals instead of repeating the excerpt. The corrected record links the CSV and explains its device observations; CSV cells and execution scope are unchanged. Source excerpts are another way displayed totals can become stale.

The [MC shuffle extract](../../experiments/p-asm-files/shuffle-pressure-20261010.csv) repeated this trap on October 10: 515 CSV records match after CRLF→LF repair. Raw `results/p-shuffle-pressure-20261010.tar.gz` retains the failed publication check and parsed-value comparison; compiler measurements are unchanged.

## CRLF inside a quoted notice field

The [pipe ring/cache prototype](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/analysis.md)
already used LF CSV record endings, but its first staged whitespace check
returned 2 for an original CRLF inside a quoted, two-line console notice.
Valid CSV quoting did not prevent Git from treating that physical carriage
return as trailing whitespace. Numerical extraction and all 48 native KVM
cases had passed before this separate host publication failure.

The extractor changed only notice representation to reversible JSON strings.
Every parsed non-notice field stayed identical; decoding the JSON and applying
the original trim reproduces the old notice fields. Full decoded fragments,
including the now-retained final CRLF, occur verbatim in the unchanged raw
console. The adjacent CSV records the failed check. The original CSV,
extractor and reproduced diagnostic remain compressed under
`results/px1-pipe-ring-resize-cache-20261010a/`, cited by that analysis. This
repairs publication representation without another KVM run or a new gate;
changing the record terminator alone cannot remove embedded source CRLF
without also changing a log field's value.

## CPU evidence recurrence, 2026-10-11

The CPU step again emitted default CRLF. Its pre-commit whitespace guard
stopped the dependent commit; no new parent commit was pushed by that failed
attempt. `results/u-percpu-symbols-20261011/csv-whitespace-before.log.gz`
retains the diagnostics. Explicit LF records pass the final guard without
changing parsed verdicts or execution. [Analysis/CSVs](../archive/experiments/u-imports/percpu-symbols-20261011.md).
The retained report writer now sets its record terminator explicitly.

The October 11 [P trap-context extract](../../experiments/p-asm-files/BATCH.md)
repeated default CRLF on 456 physical lines. LF preserves every parsed field;
`results/p-trap-context-20261011.tar.gz` retains the reproducer, whitespace
diagnostic and `csv-publication.json`. The staged check returns 2; the
`--no-index` reproduction returns 3, which also includes its ordinary diff
status. An initial assertion expecting 2 for that reproduction was corrected.
Neither publication repair changes the scoped compiler results.


The [WK preparation checkpoint/CSV](../history/wk-runs/wk-20261011T081925Z-preparation-checkpoint.md) repeats the default writer trap on October 11. The staged check stops the dependent commit; `results/wk-20261011T081925Z/preparation-checkpoint/csv-whitespace-error.log.gz` retains it. Explicit LF emission preserves all 1,336 parsed records; compiled/preparation counts and parent rows are unchanged.

The [register-progress report/CSVs](../../experiments/p-asm-files/register-progress-20261011.md)
repeated the default terminator. Its failure extract also contains a genuine
trailing space in a diagnostic field. LF records with quoted fields preserve
every parsed value, including that space; stripping CSV lines would change
the diagnostic. Initial files and the failed staged check remain in
`results/p-register-progress-20261011.tar.gz`, under `publication-before/`.
The failed check stopped the dependent commit; compiler and KVM results did
not change during the format repair.

The [callback-result extract/CSV](../archive/experiments/sc-static-calls/CALLBACK-RESULTS-20261013.md)
repeats default CRLF on October 13: the temporary commit index's whitespace
check refuses all 126 lines. Explicit LF preserves parsed fields; the retry
passes. `results/sc-callback-results-20261013/csv-newline-publication-refusal.log.gz`
retains the refusal. This changes publication formatting, not compiler results.

P's October 13 [fixed native scalar effects/CSV](../../experiments/p-asm-files/native-scalar-effects-20261013.md) repeats the default CSV terminator: all 74 CRLF records fail the private-index whitespace check. Explicit LF endings preserve every parsed record. `results/p-native-scalar-effects-20261013/csv-initial.gz` and `csv-whitespace-failure.log.gz` retain the original extract and reproduced diagnostic; no measurement changes.

The [discarded-addressability extract/CSV](../archive/experiments/sc-static-calls/DISCARDED-ADDRESSABILITY-20261013.md)
again uses default CRLF. The private commit index rejects all 18 lines before
commit or shared-index installation. LF normalization preserves every parsed
field; the compressed raw retains the original CSV, diagnostic and equality
check. Compiler controls and saved WK counts remain unchanged.

V's [October 14 outlined-byte report/CSV](../../experiments/v-verifier/OUTLINED-BYTE-WRITERS-20261014.md) repeats CRLF. The staged check failed, but the tool's nonzero return was ignored and the dependent commit proceeded. Before pushing, the owned commit was amended with LF endings; all parsed rows match. `results/v-contract-regressions-20261014/csv-initial.gz` and `csv-whitespace-failure.log.gz` retain the original extract and actual diagnostic. Publication commands now stop on the checked return value; execution outcomes are unchanged.

V’s [checked direct-pointer report/CSV](../../experiments/v-verifier/NATIVE-PERMUTED-PACKETS-20261014.md) repeats the default terminator on October 14: the staged whitespace check returns 2 and stops the commit. Explicit LF preserves all 92 parsed data rows, reducing 20,249 to 20,156 bytes. `results/v-native-permuted-packets-20261014/publication/` retains the reconstructed initial format, reproduced no-index refusal (return 3) and parsed-value proof; compiler/KVM outcomes do not change.

SC's [October 14 descriptor-read extract/CSV](../archive/experiments/sc-static-calls/NATIVE-DESCRIPTOR-READS-20261014.md)
repeats CRLF on126 records. The private-index check stops publication;
explicit LF preserves every parsed field. `publication-first.csv`,
`publication-first-check.log` and `csv-normalization.json` remain in
`results/sc-native-descriptor-reads-20261014/evidence.tar.gz`; compiler/KVM
verdicts are unchanged.

WK’s [typed linked-scheduler readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/px2-typed-linked-set.md) repeats the default terminator on two new CSVs (ten physical records total). The tracked-worktree check omits untracked files; the staged publication check stops the commit. Explicit LF preserves every parsed field and the retry pushes in efb7374cf. Actual publication diagnostics, clearly labelled reconstructed CRLF extracts, parsed-field equality and corrected extraction source are compressed in results/wk-sched-compiler-refresh-20261015T113914Z/sched/runtime-typed-readback/. No compiler/KVM verdict changes.

The [October15 constant/packet check](../../experiments/p-asm-files/constant-packets-20261015.md) repeats the default CSV CRLF refusal during isolated commit preflight. Six key CSVs are normalized to LF before publication; compilation and guest products stay unchanged. Raw: results/p-constant-packet-20261015/publication-crlf-preflight.log.gz.

SC’s [current-frontier readback](../archive/experiments/sc-static-calls/CURRENT-FRONTIER-20261016.md) repeated the default CSV terminator on October16. The private-index whitespace check stopped publication before updating HEAD. Explicit LF emission preserves all7 parsed records across both extracts; the actual failed check, initial CSVs and parsed-record comparison remain in `results/sc-current-frontier-20261016/`. No compiler or execution outcome changes.


The [October17 native source-context contracts/CSVs](../experiments/p-asm-files/native-context-contracts-20261017/analysis.md) repeat default CSV CRLF. The private staged whitespace check stops before commit. Normalize the extracts to LF and compare every parsed CSV cell before retrying;the original publication refusal and equality control remain under results/p-native-context-20261017/. Execution verdicts do not change.


The [October17 native boundary composition extract](../experiments/p-asm-files/boundary-contract-composition-20261017/analysis.md) repeats default DictWriter CRLF. The private staged whitespace check stops before commit;explicit LF terminators repair all10 CSVs while an independent readback preserves every parsed row. Compressed publication-check-failure and publication-format records retain the defect and correction.

WK cold-horizon preparation recurred on2026-10-17:two ad-hoc CSV writers used the default CRLF,so the explicit-path publication stopped at`git diff --cached --check` before any commit or KVM call. Normalize the two outputs to LF and use the shared writer for subsequent extracts. Raw:`results/wk-task-agent-cold-horizon-20261017T143328Z/preparation-whitespace-failure.json.gz`;[analysis/key data](../experiments/eval/agent-evolution/task-agent-cold-horizon/preparation.md).

The October20 [compiler coverage extract](../experiments/p-asm-files/pointer-contracts-20261020/analysis.md) repeats the whitespace refusal even with explicit LF terminators: a display label ending in an empty failure message leaves a space at the end of an unquoted CSV row. Trim display-cell suffixes before writing; keep the untouched diagnostic text in raw results. This changes no parsed count or verifier verdict.

VERIFIER's [program-context report](../archive/experiments/pctx-program-context/analysis.md) repeated the default-writer trap in its final appended result row. The private-index whitespace check stopped before commit and preserved foreign staging. The final CSV uses LF record endings; unit, KVM and compiler outcomes remain those already recorded.
