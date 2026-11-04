# G: identify pooled storage by all source origins

## Question and repair

A macro expansion can emit several anonymous literals at one source file and line. The previous binder requires every individual recorded origin to have one native address, so it rejects a pooled literal even when the complete origin set uniquely identifies its allocation.

Extend the existing `SourceStaticVariables` mechanism: collect each origin's native locations and intersect their address-and-section sets. Require exactly one common candidate **before** looking at allocation bytes. Retain the complete ELF allocation, initializer representation, compilation-unit, unresolved-location, annotation, expression and other existing checks. A known native compilation unit still cannot select another unit's instance. Missing original unit membership retains the already-landed unique-native-instance fallback.

Overlapping source positions alone do not identify duplicate objects: two distinct literals can share a macro line. Compare their complete recorded origin sets instead. Identical sets with compatible compilation units remain conflicting claims, while a distinct partial set may remain independently unresolved. The existing naming-permutation and native-name claim checks remain. No content search, literal spelling, function name, suffix translation, private production storage, verifier change or typed permission selects or authorizes the binding. Ordinary call paths and tier rules are unchanged.

For example, the original `|` pool records 13 source origins. Several macro positions have many native literals, but their complete intersection contains only `0xffffffff81728ed9`, the actual two-byte `.str.35.17949` allocation. The identity proof precedes complete-byte validation; that validation does not search those candidates.

## Actual focused result

Freshly lower, package, emit and load the same 28 Native49 roots as the preceding pooled-storage step, with the same matched kernel and frozen compiler baseline. Rebuild the two affected consumers, `kernel-globals.so` and `field-tool`, with only this owned binder repair. The 19 earlier verifier-reaching roots remain in the replay to detect regressions.

| Outcome in the 28-root cohort | Before | After |
| --- | ---: | ---: |
| Original/native binding failure | 9 | 7 |
| Trusted, reached verifier | 19 | 21 |
| Verified | 0 | 0 |
| Native | 0 | 0 |

Newly verified **0**. All 19 earlier trusted outcomes retain their actual tiers and deciding diagnostics. The two newly exposed barriers are:

| Function | Actual next barrier |
| --- | --- |
| `pm_profile_show` | pointer_provenance: R1 bitwise operator &= on pointer prohibited |
| `trace_event_raw_event_sched_prepare_exec` | native_sequence: native sequence requires the privileged trusted kernel tier; x86 bytes are not verified |

`trace_raw_output_percpu_alloc_percpu` also clears its original `.str.35.17938` (`|`) binding, then stops at `.str.84.12478`. It receives no function-level clearance credit. A uniquely intersecting individual literal does not establish that all of its caller's global bindings or verifier barriers have cleared.

Remaining G roots:

| Function | Actual unresolved symbol |
| --- | --- |
| `container_dev_init` | `.str.1.22089` |
| `trace_raw_output_iomap_readpage_class` | `.str.6.15265` |
| `entry_prepare` | `.str.36.11206` |
| `trace_raw_output_pstate_sample` | `.str.18.8366` |
| `trace_set_options` | `.str.100.7538` |
| `tsx_parse_cmdline` | `.str.5.22545` |
| `trace_raw_output_percpu_alloc_percpu` | `.str.84.12478` |

[results.csv](results.csv) records every before/after deciding barrier; [config.json](config.json) names immutable inputs, commands, production load rows and diagnostic receipts. The canonical exporter rc 1 records the seven preserved binding failures. Actual verifier refusals remain trusted, with no functions moved to Native. This is a focused storage result, not a whole-class or whole-image verified-share result. No `tools.eval measure` or E9 refresh is run.

## Focused host and KVM validation

Extend the existing fixture with two distinct native literals on the same physical source line, modeling a macro expansion. The intended literal is pooled with another translation unit's origin. The old binder rejects this actual fixture with driver rc **10**; the repaired binder accepts the combined proof.

The host driver removes each origin in turn: one singleton is unambiguous, while the shared-line singleton must stay unresolved even though one candidate has matching bytes. A partial original source claim must not suppress the complete unique proof, and that partial claim must itself remain unresolved. Identical complete claims still fail. Existing changed-bytes, mutable-storage, false-position, unrelated-origin, named-object and wide-literal controls remain.

The existing pytest/KVM node passes: **1 passed**, the existing marker warning, **90.64 seconds**. Its original `alias_step` differential control executes ordinary verified BPF: **4096 comparisons, 0 errors**, against the native oracle. The execution adapter uses independent map storage. Anonymous source/native identity is exercised by the host production binder; this is not an in-place native/Linux memory execution claim. No new pytest node or full suite is added.

## Limits and next

G has fallen from 9 to 7, so continue its remaining exact-storage ambiguities and missing origins, then E enclosing-object extents and offsets. Multiple common native locations remain ambiguous even if one allocation's bytes match. Incomplete or changed original/native source evidence is not repaired by guessing or by treating equal contents as identity. The next pointer and native-sequence mechanisms retain their existing owners.

After all owned jobs completed, reclaim **52621312 allocated bytes** from completed diagnostic/tool/verdict/Python caches, duplicate immutable input copies and the disposable guest filesystem. Keep original source units, final binaries and raw receipts. No peer scratch is removed; own `/var/tmp` scratch is cleaned and remained below 15 GB.
