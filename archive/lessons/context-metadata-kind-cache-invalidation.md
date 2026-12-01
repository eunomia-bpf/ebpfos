# Unused context metadata names invalidated every unit hash

Standalone bitcode can carry metadata-kind names registered elsewhere in its LLVM context. Equal complete printed IR therefore need not produce equal input bytes, and content-addressed compilation can correctly miss despite an apparently unchanged function.

## What happened

On 2026-10-10, [ab8bd87e](https://github.com/eunomia-bpf/ebpfos/commit/ab8bd87ea38d2661c9bc87c8854afdc77c47d9a1) published the compilation checkpoint and saved sample below. Admission preparation was still pending; this is not a completed incremental timing or executed-entry result.

The October 10 [canonical compiler checkpoint and CSV](../history/wk-runs/wk-20261010T110731Z-compiler-checkpoint.md) found zero matching bitcode input hashes among 20,965 original functions, despite identical canonical inputs. All 21,293 original/auxiliary terminal compilation results missed; the clock through compilation was 2,319.239 seconds. Multiple prepared-image/compiler changes prevent attribution of all misses to one cause.

One saved sample isolates a serialization difference: old/new `to_ratio` bitcode is 5,044/4,968 bytes, but LLVM 18.1.3 prints identical complete IR. `results/wk-20261010T110731Z/compiler-checkpoint/` retains both textual outputs and analyzer dumps. The metadata-kind block includes names registered in the source LLVMContext even when this extracted unit does not use them. Removing two unrelated source-image registrations shifts that block and downstream bitcode offsets. A hash of actual bytes correctly misses; a source-body label would hide real changes elsewhere.

The explicit later [4daa068c control](https://github.com/eunomia-bpf/ebpfos/commit/4daa068c07bbaf4786f97c86e3334848cda18971), also dated 2026-10-10, implements fresh-context serialization. Two actual 32-function shards retain identical full IR and graph manifests; normalized old/new `to_ratio` inputs become identical 4,456-byte units. The first sample arm executes all six frozen compiler stages; the second restores the full terminal result, including six logs. Its 4,384-byte ELF matches both arms and the active object. Eight existing extractor controls pass; independent readback compares 132 compressed payloads with zero compiler/KVM calls. Raw `results/wk-20261010T110731Z/unit-context/` and the [analysis/CSV](../history/wk-runs/wk-20261010T110731Z-unit-context.md) retain actual inputs, failed diagnostics and comparisons. This selected later result does not retrospectively explain every checkpoint miss.

## Root cause

The next [132432 complete compilation checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-compiler-checkpoint.md)
adopt the isolated-context serializer: 13,932 originals compile, +36 with no
losses, and zero original input hashes match the preceding representation.
All 21,309 outcomes are accounted for by 21,308 terminal misses and one real
`tnum_const` hit from the earlier selected control. The 1,864.085743-second
clock includes canonical setup and completed compilation; source contracts
and multiple compiler artifacts also changed. This records the migration
boundary, not evidence that the subsequent warmed changed-rule replay meets
the minutes target. Full admission and closure remain pending.

The observed trap is assuming that standalone bitcode contains only its unit's registered metadata names. Reusing the source context during cloning carries unrelated registrations into serialization. The saved sample's analyzer and identical printed IR establish this serialization difference; attributing every whole-image miss to that sample would be an unsupported inference. [Checkpoint scope](../history/wk-runs/wk-20261010T110731Z-compiler-checkpoint.md).

## Options and trade-offs

A fresh context populated from the complete unit's LLVM assembly can omit unused names while retaining actual attachments, source ABI/debug contracts, globals, attributes and use-list order. This needs faithful round-trip and actual-input controls; dropping used metadata or changing cache keys without changing compiler input would be inappropriate. At the cited checkpoint this is a proposed normalization, not a demonstrated whole-image cache repair.

Keeping raw-byte keys is correct but repeats compilation when unrelated registrations alter serialization. Normalizing the actual compiler input adds extraction/reader effort and must preserve Linux code and contracts; hashing only a source-body label is cheaper but hides real input changes. The stock verifier still checks the same actual program, and this host serialization choice grants no pointer authority. [Design P2/P4/P9](../../docs/design.md) permits faithful per-function preparation and unchanged-result reuse. Runtime cost, cache recovery and changed-rule admission remain unmeasured in this checkpoint.

The later chosen serializer sums 18.325138 seconds for the selected shards versus 15.886688 for the shared-context control: measured extraction overhead of 2.438450 seconds. It requires a one-time representation migration, while preserving actual byte keys rather than relabeling old results. The 0.240888-second sample compiler/cache clock excludes normalization and earlier diagnostics; it supplies no typical incremental rerun time. [Measured trade-offs](../history/wk-runs/wk-20261010T110731Z-unit-context.md).

## Decision and rule location

[Design P9](../../docs/design.md) owns content-addressed compilation and unchanged-result reuse. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution claims and verifier invariants. This finding changes no verifier rule or budget and supplies no new admission or completed changed-rule timing.

The later actual serializer is [writeUnit in batch_units.cpp](../../tools/componentizer/whole_kernel/batch_units.cpp), with `--unit-context=false` retaining the prior comparison. The active full run keeps its frozen compiler. After publication, [eb2175b0](https://github.com/eunomia-bpf/ebpfos/commit/eb2175b0c04781805ef902b367f5b7cc71760cd0) retired generated control units/cache/build files only; source, scripts, measured tool, tables and original audits remain. [Retained cleanup scope](../history/wk-runs/wk-20261010T110731Z-unit-context.md).

## Notice it early

The [November 1 global-type sharing control](../../experiments/p-compiler/global-type-sharing/analysis.md)
exposes a second effect of the long-lived source context. Sharing immutable
types only from cloned functions misses graphs reached later through global
and native-declaration metadata. Those distinct clones outlive the unit that
requested them. Extending the existing sharing helper to all mapped source
objects reduces controlled peak RSS while retaining exact unit bytes and
source-value remapping. Fresh-context serialization remains necessary for
stable bytes, but does not reclaim the earlier clones. The matching network
reader's SIGKILL and OOM event are retained; full recovery is not inferred from
the controlled memory result or the focused native/BPF KVM pass.

Compare full actual unit bytes and complete LLVM text, then inspect bitcode context tables before concluding every source body changed. Freeze phase metrics before later loads update them. Keep the sample diagnosis separate from all-image attribution and compilation counts separate from stock admission/closure completeness.

## Related lessons

[Evidence-cache validity](offline-cache-validity.md), [eager image reading](eager-image-reading-for-selected-functions.md), [bitcode roundtrip](noop-bitcode-roundtrip.md), [fixture metadata subject](unit-context-control-expected-uncopied-metadata.md), [new stock loads versus changed objects](new-stock-loads-versus-changed-objects.md).

The [unit-context fix and adjacent CSV](../history/wk-runs/wk-20261010T110731Z-unit-context.md) implement that round-trip only for extracted units. A fixture reproduces the old miss, retains identical bytes after unrelated metadata registration changes, and changes bytes for a used source contract. Eight prior extraction controls pass; 64 actual source functions retain identical complete printed IR and graph manifests. Scoped shared/isolated extraction clocks are 15.887/18.325 seconds, an added host cost rather than a demonstrated full-rerun speedup. The old/new actual `to_ratio` inputs normalize to identical 4,456-byte bitcode, preserve the complete printed input, and reuse a 4,384-byte object after six real frozen pipeline stages. That object also matches the active full run's object exactly. Independent readback checks 132 compressed/workspace files, six restored stage logs and the sample object, with no compilation/KVM calls. Raw: `results/wk-20261010T110731Z/unit-context/`. Old input representations still require a one-time migration; no old cache record is silently assigned a new key. The live watcher remains frozen until its next normal snapshot, and changed-rule end-to-end timing remains pending.

The [bulk native-provider replay/CSVs](../../experiments/p-asm-files/native-provider-bulk-20261015.md)
repeats the context-table distinction on41 complete native units. Reading the
canonical source in a separate shared context removes an unused PGOFuncName
kind: all41 bitcode hashes change, while complete printed modules (apart from
llvm-dis's loaded-file comment) and all41 native objects after debug stripping
are byte-identical. Retained analyzer kind blocks identify that registration;
actual hashes are not relabelled. Raw: results/p-native-provider-bulk-20261015/.
No admission, execution or whole-image speedup follows from this host check.
