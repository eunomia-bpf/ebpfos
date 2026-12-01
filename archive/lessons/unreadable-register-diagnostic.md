# A terminal register-initialization failure became an empty diagnostic

A verifier report can retain a rejection verdict while losing its actual cause. If the message parser does not recognize a stock diagnostic spelling, clustering and attribution can mistake an earlier optional note for the failure or leave the body unexplained.

## What happened

On 2026-10-10 [74668b54](https://github.com/eunomia-bpf/ebpfos/commit/74668b54) recovered `map_lsapic_id`'s terminal **`R0 !read_ok`** at instruction 17, EXIT on its NULL-argument path, from the completed `wk-20261010T001808Z` load. The frozen row recorded a rejection with an empty message and `no_diagnostic`; the [53-loss CSV](../archive/experiments/u-imports/wk-001808-losses.csv) preserves both that row and recovered message, class and instruction. The original verifier member remains identified as `results/wk-cache/records/51/518cab81053cacfcdfb94eba107ac6485af723fdb7d73cb1b7f34ce2ff6816c2.zip:verifier`.

The [U analysis](../archive/experiments/u-imports/STATUS.md) records 49 passing host report tests. The [regression](../../tools/eval/whole_image/test_batch.py) covers the named body, its preceding optional `UNKNOWN` argument-description note and an unreadable call-input register. No guest control was rerun for this extraction, and no admission count changed.

## Root cause

Both terminal-message extraction and failure classification omitted the `R<n> !read_ok` spelling. The original load continued beyond the optional BTF note before reaching the actual failing EXIT. The [parser repair](https://github.com/eunomia-bpf/ebpfos/blob/74668b54/tools/eval/whole_image/run.py) adds that spelling to both stages; this is a reporting defect separate from the source return-register requirement.

## Options and trade-offs

Keeping raw logs with an unknown class preserves recovery evidence but leaves failure clusters incomplete. Recognizing the observed spelling in the existing parser is a small correction backed by the actual body and call-input forms. Treating every earlier error-looking line as terminal would falsely blame the optional BTF note. Repairing the function ABI or changing verifier limits based on the empty report would change compiler or safety behavior without addressing this observed parser bug. The selected fix preserves Linux inputs, stock verdicts and runtime performance and supports [Design Measurement](../../docs/design.md); its host tests establish report handling, not new stock admission.

## Decision and rule location

[WK report extraction](../../tools/eval/whole_image/run.py) owns terminal-message and class handling. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures, while [Design Measurement](../../docs/design.md) owns per-function verdict scope. The committed CSV keeps the old empty field rather than rewriting history as though it had always been reported correctly.

## Notice it early

Inspect a rejected named body's last executed instruction and following raw lines whenever its diagnostic is empty. Include observed stock message forms in report tests, and distinguish an earlier optional note from the terminal failure. Preserve original and recovered fields together so attribution remains reviewable.

## Related lessons

[Defined return registers](probe-defined-return-register.md), [first emitted failure](first-emitted-failure-attribution.md), [partial stock scope](partial-stock-cohort-scope.md), [middle-of-log extracts](bounded-log-previews.md).

## Native record argument recurrence, 2026-10-14

The [86-stop replay and 105-root ABI census/CSV](../../experiments/v-verifier/NATIVE-POINTER-BOUNDARY-20261014.md) recovers `arg#0 pointer type STRUCT ... must point to scalar, or struct with scalar` in four BusyBox own-body losses. Saved kfunc calls receive bounded memory for `xarray`, `ma_state`, `vm_area_desc` and `page`; the native checker requires a referenced/trusted BTF object for these pointer-bearing records. WK `05d5c1345` lands the shared parser repair during this replay: 85 struct-contract stops and one nonzero-count NULL-buffer stop, zero admission changes. The V step retains all old/new fields, 75 host report tests and the independent native ABI census. Raw: `results/v-native-pointer-boundary-20261014/`; no new guest or execution. Layout/extent alone supplies neither native identity nor trust.
