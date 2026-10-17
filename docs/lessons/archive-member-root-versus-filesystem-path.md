# A filesystem path did not name the retained tar member

An archive can retain every original file while its member names start below the filesystem path used to create it. Looking up `results/<run>/...` in a tar rooted at `<run>/...` then fails before byte validation. The [typed-store retirement extract](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv) records this observed lookup error and the successful relative-path retry.

## What happened

On 2026-10-10, [630cd336](https://github.com/eunomia-bpf/ebpfos/commit/630cd336fa3a45085e694b58c3fdc88716b5ebea) recorded a first validation lookup with an extra `results/` prefix. KeyError left raw intact. Correcting the lookup to the explicit tar root verified byte equality before raw-directory deletion. The [five-row CSV](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv) records the 89-file, 2,155,494-byte archive `results/u-typed-pointer-stores-20261010.tar.gz`, earlier pushed analysis/extract commit `2fd4a2c87`, and removal of two rejected lane-owned builds. It reports no canonical input copied or deleted. The original lookup traceback is not reproduced in that CSV; this lesson attributes the failure to its retained retirement record, rather than inventing a fuller diagnostic.

The same representation trap recurred in WK's [packed-cache readback and adjacent CSV](../history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md). Its first host audit opened `results/wk-20261010T110731Z/compile/0/assembly-requirements.gz`, but the completed compile phase had bundled that payload into `compile.zip` as `0/assembly-requirements.gz`. Raw `packed-cache-restore/audit-first.py.gz` and `audit-first.log.gz` retain the `FileNotFoundError`. Corrected member-relative ZIP reads compare all four arms' 17,056 files against actual parent objects, units and stage logs; no compiler/KVM calls or archive expansion are needed. The evidence was retained until the successful readback and publication.

## Root cause

The recorded filesystem prefix was outside the archive's explicit member root. Treating the filesystem path as a member identity produced the failed lookup. This is the explanation in the [validation_retry row](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv), not evidence that bytes were missing or corrupt.

## Options and trade-offs

- **Use the original filesystem path unchanged:** convenient, but fails this actual member lookup and cannot establish archival equality.
- **Expand/copy an archive to recreate the path:** costs shared disk and adds cleanup work without improving compiler semantics or stock admission; it is unnecessary for member validation.
- **Resolve from the explicit member root and compare retained bytes:** the successful choice preserves evidence without expansion. It costs a small reader correction and byte-validation work, protects this observed evidence-loss risk, and fits [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence). No verifier or kernel performance result follows.

## Decision and rule location

The [retirement record](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv) owns the corrected lookup outcome. [AGENTS.md](../../AGENTS.md#execution-evidence) owns publication before raw deletion; this lesson adds no identity gate or compiler rule. The unsafe typed-store candidate remains a separate [read-facts lesson](typed-store-read-facts.md).

## Notice it early

Inspect the actual tar member root before translating a source path, and validate the existing members without extracting large inputs. A lookup exception must retain the raw directory until the corrected check succeeds. This proposed early check follows the [observed failed/successful validation](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv).

## Related lessons

[Archive relocation](archive-relocation.md), [nested guest logs](nested-guest-log-archives.md), [publication before retirement](raw-retention-before-data-publication.md), and [canonical inputs](canonical-inputs-tmp.md).


## Runtime input archives retain different source roots,October17

The [364-entry coverage setup and diagnostics](../history/wk-runs/wk-linked364-20261017T050549Z/analysis.md) encounters runtime-source/ in the actual RT cpu-offers inputs.zip,where the earlier CPU-arrivals runtime-inputs.zip uses source/. The generic observation reader now selects an existing exact member under either recorded root before its existing image-input fallback. Host checks read all5 required source files from both actual archives. No source body is invented,and archive selection does not establish execution. The launcher also initially guessed runtime364 from cohort364,although the actual unchanged aa83 image remains under runtime358;that failed before QEMU. The corrected launch borrows the real image and retains its measured hash rather than manufacturing a cohort-derived image path.

The [October17 ordinary-import replay readback](../../experiments/wk-whole-kernel/ordinary-imports/replay-readback.csv) repeats the member-spelling trap in a compiler include graph:clang reports paths containing`../`,while Python ZIP writing normalizes those components. The first158-member name-set check stops before any retirement;raw`results/wk-ordinary-imports-20261017T160739Z/archive-first-readback.json.gz`retains it. Resolving repository dependency paths before assigning archive names then compares all158 actual members byte-for-byte. The actual objects,canonical input references and KVM verdicts are unchanged.
