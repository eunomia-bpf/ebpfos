# Image-wide roles were checked against a different request’s bound

A size limit applies to the object it protects. Image-wide component unions, one loaded closure, published roles and continuation edges are different sets.

## What happened

On 2026-09-22 [commit 837e58b1](https://github.com/eunomia-bpf/ebpfos/commit/837e58b1) found 493 image-wide designations compared with a 64-entry per-epoch edge limit. On 09-24 [commit 8382f61b](https://github.com/eunomia-bpf/ebpfos/commit/8382f61b) found a separate membership check excluding 103 assembly/KOperation symbols actually present in the image. [commit d5d818e0](https://github.com/eunomia-bpf/ebpfos/commit/d5d818e0) then corrected the publication bound from 64 continuation edges to 16 package entries: 17–64 roles had passed an earlier check but could not fit the package. These were preparation failures and corrections, not new stock admissions.

The complete [September 22 scope patch](https://github.com/eunomia-bpf/ebpfos/commit/837e58b14332316acb7e243ad6e6283feca10432) checks the manifest kind, nonempty identity/layout lists, uniqueness and agreement of their component sets; absent scope remains optional. Its fixture creates these lists directly. Inference from the source: this establishes declared-set consistency, not that the named instruction bytes were submitted to or accepted by the verifier. The function and fixture call that set authenticated, but neither performs a BPF load. The later [symbol-union repair](https://github.com/eunomia-bpf/ebpfos/commit/8382f61b95395b5c7f3cbbee7115f19195e83ea2) applies ordinary, assembly and KOperation membership to both roles and edges; the 471/368/103 counts and successful rebuild are attributed commit observations, with no raw directory named there.

The original 70-role negative control in [837e58b1](https://github.com/eunomia-bpf/ebpfos/commit/837e58b14332316acb7e243ad6e6283feca10432) formats small integers as 64 hex digits. Their leading 16 bytes are zero. The [decoder introduced that morning](https://github.com/eunomia-bpf/ebpfos/commit/9af55b5b588a071748df82df9290ce324e7cfc89) rejects that prefix, and role validation calls it before the final count check. Inference: accepting any exception in this fixture permits a pass without reaching capacity validation. The additional [September 24 boundary control](https://github.com/eunomia-bpf/ebpfos/commit/d5d818e060a391af566af9223a60bb60f68854cd) deliberately uses nonzero prefixes, requires 16 roles to succeed and 17 to fail, and changes the actual bound to the package's 16 slots. These are inspected host fixture assertions; this audit ran no control or guest and recovered no execution log.

## Root cause

The producer and consumer used different universes and borrowed a neighboring structure’s numeric limit instead of the real request’s capacity. The first negative fixture also had an earlier invalid-identity refusal, so its generic exception assertion could not isolate the intended overflow. [Validation order and fixture](https://github.com/eunomia-bpf/ebpfos/commit/837e58b14332316acb7e243ad6e6283feca10432).

## Options and trade-offs

Raising a limit or truncating roles avoids one refusal while changing safety or dropping work. Applying each actual structural capacity and actual closure membership costs little and catches the observed mismatch. Removing redundant historical identity gates is consistent with current L1; memory-safe request bounds still matter. This changes neither Linux source behavior nor stock proof budgets and establishes no performance gain.

Valid maximum/maximum-plus-one controls cost little host setup and distinguish the actual capacity from earlier input failures. A generic negative fixture is easier to write but can stay green when the intended check is absent. Consistent metadata is useful input validation; claiming stock admission from it would bypass the compiler/verifier obligation. Neither repair changes Linux behavior or measures runtime speed. Today's [design Compilation/Verification](../../docs/design.md) requires the actual complete programs and typed exports, rather than reviving the historical successor-image machinery.

## Decision and rule location

[AGENTS.md check hygiene/L1 invariant](../../AGENTS.md) and [design compiled runtime](../../docs/design.md) own real safety bounds. The old package/edge machinery is retired; its constants are not current architecture rules.

## Notice it early

Name the bounded structure and set explicitly. Test its real maximum and one above it, including non-main-section symbols. Make every other field valid and check the refusal cause, so a zero identity cannot stand in for overflow. Trace an admission claim to the actual submitted program and verifier outcome; list agreement alone is not that observation. [First control](https://github.com/eunomia-bpf/ebpfos/commit/837e58b14332316acb7e243ad6e6283feca10432), [corrected boundary control](https://github.com/eunomia-bpf/ebpfos/commit/d5d818e060a391af566af9223a60bb60f68854cd).
