# TSV output corrupted original assembly fields

Source assembly and diagnostics can contain characters that a tab-separated report treats as delimiters. Unquoted fields change the evidence when parsed. [Observed report corruption](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## What happened

At 09:34 UTC on October 5, [7717aac9d](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c) records a valid multiline candidate becoming three malformed TSV rows, while tabs and quotes in an LLVM function name corrupted its intrinsic report. The shared C++ writer quoted fields containing tab, carriage return, newline or quote and doubled embedded quotes. Both regression cases failed on the preceding plugin and passed after repair; all 24 host tests passed. Raw: `results/q-kop-report-fields-20261005/`. [Whole dated report](https://github.com/eunomia-bpf/ebpfos/blob/7717aac9db22/experiments/p-planner/kop-opcodes/STATUS.md), [manual](https://github.com/eunomia-bpf/ebpfos/blob/7717aac9db22/tools/componentizer/plan/koperation-data.md).

The controls parsed the candidate and intrinsic reports with the ordinary CSV reader configured for tabs, recovered one record and compared the original family/source/assembly/function-name bytes. Fresh data emission for the same 1,016-root IR matched all sixteen preceding files, including eleven runtime headers and 4,659 intrinsic rows. No descriptor, proof or native byte changed, no KVM batch or full census was rerun, and no root gain was established. The status refers to the preceding relocation experiment's two image outcomes rather than claiming new execution. [Original controls and report](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c), [explicit relocations](explicit-relocations.md).

## Root cause

The emitter concatenated raw fields with tab/newline delimiters. Inference: source spelling and LLVM symbol names were assumed to fit one unescaped cell, so the consumer interpreted their internal bytes as structure. [Old writer and shared replacement](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## Options and trade-offs

Replacing unusual bytes simplifies output but loses original source evidence. Byte-preserving quoting with a matching parser costs small reporting effort and keeps comparison honest. A binary format preserves bytes but makes inspection less convenient. These choices leave Linux behavior, stock-verifier acceptance and runtime speed unchanged; the benefit is accurate compiler diagnostics under current Measurement. No source/IR matching rule or performance gain was added. [Repair and measured scope](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c), [Design Measurement](../design.md).

## Decision and rule location

The observed corruption was fixed by one C++ writer shared by candidate and intrinsic reports. [AGENTS.md Safety invariant](../../AGENTS.md) owns honest raw failures; report writers and readers preserve spelling at their format boundary. This is reporting behavior, not a new product gate. [Shared writer repair](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## Notice it early

Round-trip fields containing delimiters and embedded quotes. Compare recovered bytes with the original source and symbol name as well as the record count; a one-record report alone can still contain changed spelling. The original controls check both. [Historical controls](https://github.com/eunomia-bpf/ebpfos/commit/7717aac9db22a80247841c501e712febf2717f5c).

## Related lessons

[Stale output files](stale-output-files.md), [guest output attribution](guest-output-attribution.md), [explicit relocations](explicit-relocations.md).

## Retained CSV comparison

The [static-field correction record](../history/data/m2-static-field-correction-20261007.tar.gz.md) also exposed a readback error: feeding `blob.splitlines()` to `csv.reader` stripped embedded newlines from the quoted `compiler_diagnostic` value in `closure-compilation-attempts.json`. The comparison reported lost observations even though the extract retained them. Reading the complete blob through `io.StringIO` preserves those characters and confirms all original observations remain. This was a reporting comparison failure, not a compiler or experiment failure.
