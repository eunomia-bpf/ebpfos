# A case input and a snapshot produced the same output key

Case inputs and observed snapshots shared a flat naming scheme, producing
duplicate keys with different meanings. A strict reader refused them; another
reader overwrote the input, despite retaining unique final CSV headers.

Read this as one reporting trap: preserve ordered raw fields until the actual
source schema assigns each occurrence its meaning. The pipe input/snapshot
collision below and the [two fault counters](#duplicate-case-output-label)
are recurrences; both original records, failures and trade-offs are retained.

## What happened

The [October25 native-import replay/CSV](../../experiments/p-asm-files/preserve-native-imports-20261025/analysis.md) initially compares ELF files by `load_index` across concurrent source replays. That index is local to each replay: it compares `proc_ns_get_link` against `do_thaw_all_callback` and falsely reports 14 changed objects. Match the stable function ID and name first, then read each side's own load index. Both corrected comparisons find all 74 direct objects and permission tables byte-identical. The invalid comparison remains named as a diagnostic beside its correction; it supplies no compiler delta or admission evidence.

The October 23 [scalar-memory replay](../../experiments/p-asm-files/scalar-memory-refresh-20261023/analysis.md)
repeats the file-key collision when a retained compiler bank points to several
files named `unit.bc.gz` in different source directories. Materializing each
under that basename loses the image-ID paths expected by the linker. Name
cache entries by their recorded image function IDs and storage format; the
original file basename is independent of that key. The failed preparation
stays diagnostic, and the corrected paired links retain the original bytes.

The October 23 [fresh-production CRC study](../../experiments/eval/git-crc-agent8-fresh-20261023/analysis.md) repeats the name collision inside orchestration: an index loop reused the component-artifact variable `data` for index bytes, so transport construction raised `TypeError` before any KVM launch. Naming those bytes `index_data` preserves the artifact dictionary. The original source and failed host setup remain in `results/wk-git-crc-agent8-fresh-20261023-01/`; the retry charges that measured 7.247 s setup cost. Controller, selector and compiled bodies stay unchanged. This is a host preparation failure, not a compiler or verifier rejection. The [native-cost follow-up](../../experiments/eval/git-crc-fresh-native-20261023/analysis.md) also confused a supplied `results/` alias with its resolved scratch directory in the raw reference. Keep the logical argument for display and resolve storage for I/O; retain the original draft and readbacks when correcting the reference.

SC's [October 12 binding-body control/CSV](../../experiments/sc-static-calls/BINDING-BODY-EVIDENCE-20261012.md)
repeats the flat-name collision for files: the census wrote `before-census.json`,
then the command logger overwrote it with argv/return-code metadata. Reading
`call_graph` failed with `KeyError`. The failed reader and runner remain in
`results/sc-binding-body-evidence-20261012/failed-first/`; command records now
use `.command.json`, preserving the tool's report. The corrected comparison
passes without changing the source transform or any verifier rule. Distinct
artifact roles need distinct names, just as input and snapshot fields do.

On 2026-10-10 [81edbafc](https://github.com/eunomia-bpf/ebpfos/commit/81edbafce69de7bb09b1d7f15fd296c1cc198a4c)
published the two runs below. The data correction was published in
[2824b61c](https://github.com/eunomia-bpf/ebpfos/commit/2824b61cff8e917f436f808eca759d1fe79bd69b),
then [b215bde3](https://github.com/eunomia-bpf/ebpfos/commit/b215bde3d912deefd2dbde7dc4c494b4244b58ee)
consolidated the duplicate lesson into this file.

The first [occupied-pipe shrink run](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md)
completed all 48 native KVM behavior checks, but each case emitted two
`seed_bytes` fields. The first described one queued file buffer's input
length (1, 7 or 4,096); the second described the warm seed snapshot's total
queued bytes (4,096 or 8,192). Turning those pairs directly into a dictionary
would silently replace the input dimension with a different measurement.

A strict host diagnostic returned 1 on row 0 with `ValueError: ambiguous CSV
keys`. Its original client, diagnostic source and exact failure output are
compressed under `results/px1-pipe-ring-shrink-rejection-20261010a/`.
The client repair changes only the input label to `queued_chunk_bytes`.
The corrected KVM run, `results/px1-pipe-ring-shrink-rejection-20261010b/`,
passes another 48 cases without duplicate labels.

The committed extractor also retains the first run's complete data. It
renames only the first literal label between `wrapped` and `path`, leaving
both original integer values intact, and marks those 48 records as repaired.
The adjacent CSV includes both runs and the failed diagnostic. A known
field-name repair can recover intact data without replacing measured values;
re-execution checks the repaired producer, but cannot stand in for the
original measurements.

## Root cause

The input name and the seed snapshot's prefixed `bytes` field collided in
one record. The original raw `first-duplicate-client.cpp.gz` print loop
retains both occurrences; the later writer uses `queued_chunk_bytes`.
The [field-schema table](../history/data/px1-pipe-ring-shrink-rejection-20261010a.field-schema.csv)
keeps case 0's input 1 and observed warmed bytes 4,096 independently.

Keep input names distinct from snapshot-stage names and check for duplicate
keys before constructing a record dictionary. That small reporting check
catches this observed overwrite risk; it is not a compiler admission rule,
image identity check or new provenance requirement. Separate typed records
could reduce name collisions at additional reporting effort. These choices
change neither Linux behavior nor verifier semantics. The executed native
controls establish no compiled migration or switching result.

[AGENTS.md](../../AGENTS.md) owns honest failures and execution evidence;
the [prototype analysis and CSV](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md)
retain the 96 cases, exact label normalization and original failure separately.

The data-lane reader encountered the overwrite in its first published named extract of the original run: its dictionary retained warmed snapshot bytes but omitted a separate input-length column. Generic log extracts and compressed raw retained both original occurrences. The [corrected cases](../history/data/px1-pipe-ring-shrink-rejection-20261010a.cases.csv) name the first value `input_bytes_per_buffer` and retain `seed_bytes` for the warmed snapshot, while the producer's extractor uses `queued_chunk_bytes`. The [field schema](../history/data/px1-pipe-ring-shrink-rejection-20261010a.field-schema.csv) preserves both occurrences and meanings from the original writer. Independent queued-byte/warmed-page relationships confirm the recovered labels; no guest or numeric observation was changed. A unique final CSV header alone cannot detect input values already overwritten. [Original-run analysis](../history/data/px1-pipe-ring-shrink-rejection-20261010a.md), [related duplicated inferred headers](headerless-result-tables.md).

## Options and trade-offs

These reporting choices are inferred from the [repair](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md).
Last-value dictionary parsing is cheap and loses an input dimension. Refusing
duplicates detects the observed bug but leaves extraction incomplete. Keeping
ordered occurrences until the actual source schema assigns names costs small
reader effort and preserves both original values. Renaming the future writer
prevents recurrence; rerunning it checks that repair but cannot replace original
measurements. Separate input/snapshot records cost reporting changes and avoid
the shared namespace. Guessing meanings from equal-valued cases is unsupported.
These choices change no Linux semantics or stock acceptance and measure no
product performance. They fit [Design P4 and Measurement](../design.md) by
retaining the stated test inputs and real failure rather than inventing data.

## Decision and rule location

The [producer extractor](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/extract.py)
and adjacent CSV retain literal first-label normalization and the failed
diagnostic; the data assessment and field-schema CSV retain its own names.
[AGENTS.md Execution evidence](../../AGENTS.md) owns honest evidence and
publication before deletion. No duplicate lesson is restored and no new
compiler admission or repository-wide identity gate is introduced.

## Notice it early

Inspect ordered raw occurrences before constructing a dictionary. Compare
requested inputs with queued-byte and warmed-page relationships, including
a case whose colliding values differ. Keep original writer/rows, strict-reader
failure and corrected names; unique CSV headers alone cannot reveal a prior
overwrite. Distinguish repairing extraction from executing the repaired writer.

## Related lessons

[Headerless tables](headerless-result-tables.md),
[request words versus arguments](differential-request-words-versus-call-arguments.md),
[pipe shrink rollback](px1-pipe-shrink-rollback.md).


## duplicate-case-output-label

### Two observed fields used the same output label

A dictionary can silently overwrite a measured value when the producer prints
the same key twice. A plausible surviving value is not the complete observation.

#### What happened

On 2026-10-10, [9d942b06](https://github.com/eunomia-bpf/ebpfos/commit/9d942b06df8a223461e0ae63165de6c8d7c44bed)
retained `a_third_faults` twice per third-fault row: first the page-two count
(zero), later the third-sleep total (three). The initial extractor failed
before writing CSV. The repair preserves both by source-schema position,
renames the first `a_page_two_faults` and checks unique CSV names. The client
label was corrected after the run; executed behavior and values were unchanged.
[Analysis and 56-row CSV](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md)
cite compressed `results/px1-mapping-copy-third-fault-20261010a/`; there was
no guest rerun or replacement value.

#### Root cause

Two source counters shared one textual label. An ordinary key/value dictionary
would lose the earlier counter; the actual producer/schema identifies both
positions. [Reporting repair](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/extract.py).

#### Options and trade-offs

Accepting the last key is cheap and loses evidence. Dropping every row is
honest but discards recoverable data. Explicit source-schema recovery costs
reader analysis and preserves both original values; fixing the producer
prevents recurrence without rewriting raw. A generic duplicate-tolerant parser
would conceal future collisions. These reporting choices change no Linux or
verifier behavior and supply no performance gain, consistent with
[design Measurement](../design.md).

#### Decision and rule location

The correction lives in the source-specific extractor and client output.
[AGENTS.md Execution evidence](../../AGENTS.md) owns original raw retention
and truthful analysis; no product identity gate is introduced.

#### Notice it early

Compare the ordered key list with its unique-key count before dictionary
construction. Recover collisions only from the actual producer/schema, retain
raw labels and distinguish post-run reporting fixes from executed code.

#### Related lessons

[Result outcome columns](result-outcome-column-selection.md),
[headerless tables](headerless-result-tables.md),
[third-fault evidence](faulting-mapping-copies.md#px1-mapping-copy-third-fault).

## Fresh-write request versus fresh snapshot recurrence

The [fresh pipe writer prototype](../../experiments/proto/archive/process-versions/pipe-fresh-writer-merge/analysis.md)
repeated the flat-name collision: the first `fresh_bytes` described the
1/7-byte request, while the later `fresh_bytes` described queued bytes in
the fresh snapshot. Guest a passed all 24 native cases, but its first host
extractor returned 1 with `AssertionError: duplicate fields` before CSV.
The original client/extractor and verbatim failure remain compressed under
`results/px1-pipe-fresh-writer-merge-20261010a/`.

One client output label changes to `fresh_request_bytes`; guest b passes
another 24 cases with identical native operation/module code. The corrected
extractor recovers a by ordered source-schema position, requiring exactly
two old labels and renaming only input pair three before dictionary creation.
Its 24 rows record `original_input_label=fresh_bytes`; the snapshot value
remains separate. All 336 source integers per case survive. The adjacent
61-record CSV includes both guests, four exact serial insertions and the
failed host extraction plus a separate shared-document check. A unique final
header cannot substitute for preserving the ordered raw pair list, and a
successful rerun cannot replace the first measurements. This is reporting
repair, with no Linux or verifier change.


The [fresh-writer merge record](../history/data/px1-pipe-fresh-writer-merge-20261010a.md) retains another successful guest followed by host extraction refusal: `fresh_bytes` first names the requested write length, then the fresh snapshot byte total. The corrected reader renames only the first source-defined occurrence to `fresh_request_bytes`, preserving the later snapshot and both raw values. Its cases CSV separates the failed host reader from completed Linux execution; the later run uses distinct producer labels. A unique dictionary header would otherwise conceal the lost input.

The [stable-fix prototype replay/CSV](../../experiments/p-asm-files/change-prototypes-20261024/analysis.md) restores direct and checked ELF receipts from separate load-object directories. Their numeric load indices overlap: qualify materialized filenames by phase, or a checked object can silently replace a different direct object in dependency discovery. Refresh those bytes from the requested replay when a work directory survives. The collision control retains both byte sequences; the actual replay keeps all five prior admissions.

The [repeated native evolution run/CSV](../../experiments/archive/wk/wk-seek-evolution/analysis.md) exposes the same loss across raw directories: old and new controls both end in `single/run-0`. Basename-only boot labels merged their paired samples. The shared collector now uses the complete normalized raw path and refuses duplicate application groups; controls retain both boots and refuse repeated input. The combined extract preserves all 510 rows and 912 GNU dd jobs rather than silently selecting one control. No compiler or kernel behavior changes.

## Census progress observations, 2026-10-26

The [WK continuation/CSV](../../experiments/archive/wk/wk-continuation-20261026T0145/analysis.md) initially writes every progress readback to observation.json.gz. A second readback replaces the earlier 1,900-unit snapshot; the source census log remains intact and that earlier observation survives in its tool response, not in the original receipt file. Each readback now writes a timestamped, exclusively created receipt. An actual repeat leaves two prior receipt files byte-identical and adds one new receipt, with zero compiler or guest calls. Preserve measurements separately from a replaceable latest pointer.
