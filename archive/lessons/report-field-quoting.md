# TSV output corrupted original assembly fields

Source assembly and diagnostics can contain characters that a tab-separated report treats as delimiters. Unquoted fields change the evidence when parsed. [Observed report corruption](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## What happened

At 09:34 UTC on October 5, [7717aac9d](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c) records a valid multiline candidate becoming three malformed TSV rows, while tabs and quotes in an LLVM function name corrupted its intrinsic report. The shared C++ writer quoted fields containing tab, carriage return, newline or quote and doubled embedded quotes. Both regression cases failed on the preceding plugin and passed after repair; all 24 host tests passed. Raw: `results/q-kop-report-fields-20261005/`. [Whole dated report](https://github.com/eunomia-bpf/ebpfos/blob/7717aac9db22/archive/experiments/p-planner/kop-opcodes/STATUS.md), [manual](https://github.com/eunomia-bpf/ebpfos/blob/7717aac9db22/tools/componentizer/plan/koperation-data.md).

The controls parsed the candidate and intrinsic reports with the ordinary CSV reader configured for tabs, recovered one record and compared the original family/source/assembly/function-name bytes. Fresh data emission for the same 1,016-root IR matched all sixteen preceding files, including eleven runtime headers and 4,659 intrinsic rows. No descriptor, proof or native byte changed, no KVM batch or full census was rerun, and no root gain was established. The status refers to the preceding relocation experiment's two image outcomes rather than claiming new execution. [Original controls and report](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c), [explicit relocations](explicit-relocations.md).

The retained October 3 [assembly-lifter archive](https://github.com/eunomia-bpf/ebpfos/blob/6f0d9d9ccc8de67a27f39f9bbadedc0e54dd8202/docs/history/data/p-asm-lifter-20261003.tar.gz.md) exposes an earlier related case. Its opcode-residue writer declares four fields (opcode, reachable sites, affected selected roots, assembly example), replaces example newlines, but leaves internal tabs. Splitting at every tab produces apparent extra columns. The targeted recovery treats only the first three tabs as separators and retains the complete remaining example in the [supplemental CSV](../history/data/p-asm-lifter-20261003.tar.gz.opcode-residue.csv), including empty/unparsed diagnostics. Raw: `results/p-asm-lifter-20261003/residue/unlifted-opcodes.tsv` and later stage residue tables. This repairs interpretation of that declared final field; it neither restores newlines the writer already replaced nor establishes that the later shared C++ quoting repair covered this different writer.

## Root cause

The emitter concatenated raw fields with tab/newline delimiters. Inference: source spelling and LLVM symbol names were assumed to fit one unescaped cell, so the consumer interpreted their internal bytes as structure. [Old writer and shared replacement](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## Options and trade-offs

Replacing unusual bytes simplifies output but loses original source evidence. Byte-preserving quoting with a matching parser costs small reporting effort and keeps comparison honest. A binary format preserves bytes but makes inspection less convenient. These choices leave Linux behavior, stock-verifier acceptance and runtime speed unchanged; the benefit is accurate compiler diagnostics under current Measurement. No source/IR matching rule or performance gain was added. [Repair and measured scope](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c), [Design Measurement](../../docs/design.md).

A source-defined remainder field can recover embedded tabs cheaply when its position and prior fields are known. Applying that convention to arbitrary tables would guess their schema, and it cannot restore already normalized bytes. Future writers can preserve exact source fields with matching quoting/parsing; historical extracts should retain the actual emitted value and its limits. These are report-format choices, with no Linux semantics, stock-admission or runtime-speed change. The [retained lifter report](../history/2026-10-10-p-planner-rounds.md#asm-lifter-mc-table) also keeps overlapping opcode reachability separate from mutually exclusive first failures and admissions.

## Decision and rule location

The observed corruption was fixed by one C++ writer shared by candidate and intrinsic reports. [AGENTS.md Safety invariant](../../AGENTS.md) owns honest raw failures; report writers and readers preserve spelling at their format boundary. This is reporting behavior, not a new product gate. [Shared writer repair](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## Notice it early

Round-trip fields containing delimiters and embedded quotes. Compare recovered bytes with the original source and symbol name as well as the record count; a one-record report alone can still contain changed spelling. The original controls check both. [Historical controls](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## Related lessons

[Stale output files](stale-output-files.md), [guest output attribution](interleaved-serial-records.md), [explicit relocations](explicit-relocations.md).

## Retained CSV comparison

The [static-field correction record](../history/data/m2-static-field-correction-20261007.tar.gz.md) also exposed a readback error: feeding `blob.splitlines()` to `csv.reader` stripped embedded newlines from the quoted `compiler_diagnostic` value in `closure-compilation-attempts.json`. The comparison reported lost observations even though the extract retained them. Reading the complete blob through `io.StringIO` preserves those characters and confirms all original observations remain. This was a reporting comparison failure, not a compiler or experiment failure.

## CSV/TSV membership boundary (October16)

WK's [RT200 replay](../history/wk-runs/wk-runtime-progress-20261015/utility-readback.md) initially gives RT's generic CSV collector the committed tab-separated BusyBox trace. Its default-comma `DictReader` treats the whole header as one field and raises `KeyError: function`; this is a host schema error, not a missing canonical member or a failed KVM run. `results/wk-sched-compiler-refresh-20261016T074400Z/rt-utility-readback/initial-schema-replay.log.gz` and the failed command preserve it. Parsing the original with tabs, then writing a one-column CSV of exactly1,012 unique names, reproduces all eight primary tables byte-for-byte. Preserve the declared delimiter as well as quoting when crossing report formats; filenames and matching-looking headers do not select a reader's schema. No guest or compiler reruns.

## Literal relative-path columns in replayed CSV (October16)

The [EV230 readback](../history/wk-runs/wk-runtime-progress-20261015/ev230-readback.md) initially passes an absolute --raw path to a collector whose producer used a repository-relative path. Sixteen tables reproduce exactly, but thirteen host-diagnostic raw-path fields gain the repository prefix. The [path controls](../history/wk-runs/wk-runtime-progress-20261015/ev230-path-controls.csv) show identical nonpath fields and resolved files. Reusing the actual relative CLI spelling reproduces all17 tables; the original negative CSV, failure log and corrected reader remain compressed in `results/wk-sched-compiler-refresh-20261016T084732Z/ev230-readback/`. Distinguish literal report formatting from input or verdict drift, and preserve the producer's CLI path convention when requiring byte-identical extracts. No compiler/KVM experiment reruns.
