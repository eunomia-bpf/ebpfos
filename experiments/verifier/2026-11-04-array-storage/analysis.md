# G: distinguish same-position storage by source array types

## Repair

A macro source line can contain several anonymous arrays, and a function-name constant can share a position and byte extent with another literal. Source positions alone leave seven roots blocked before the verifier.

Extend the shared `SourceStaticVariables` binder with an additional proof using fixed C-array count and the primitive element's name, bit width and DWARF encoding. Both original debug metadata and native DWARF derive that identity automatically. Cache native type descriptions beside the existing source-position/location index. Within the existing compilation-unit selection, retain matching declared array candidates and intersect all source origins. Require one native address and section **before** checking the initializer. Then retain the complete ELF allocation, extent, endianness and byte-representation checks.

The preceding origin-only proof remains active, preserving its supported instances when this additional array derivation is unavailable. Named-variable identity is unchanged. Explicit incompatible C type constructors can distinguish an unqualified primitive array; missing or unmodeled native types remain visible and block the new proof. A competing original source claim with unknown type also remains a conflicting claim. Same-type, same-extent ambiguity stays unresolved even if one candidate's bytes match. Strided, dynamic, vector or unsupported array type evidence supplies no new proof. No type, field, writer, lifetime or typed-store permission follows from ordinary symbol relocation.

This introduces no function or literal-spelling rule, guessed suffix map, search for equal native contents, private production initializer, Native-tier promotion, verifier change or ordinary-path instruction. The Python IR edit in the test is fault injection into a fixture's debug bound; it is not the production binding mechanism.

## Final focused replay

Use the same frozen Native49 source bodies, matched kernel and compiler baseline as the preceding origin-intersection replay. Overlay the owned binder repair, rebuild `kernel-globals.so` and `field-tool`, then freshly lower, package, emit and load all 28 roots. Include the 21 previous successes as regression controls.

| Outcome in the 28-root cohort | Before | After |
| --- | ---: | ---: |
| Original/native binding failure | 7 | 3 |
| Trusted, reached verifier | 21 | 25 |
| Verified | 0 | 0 |
| Native | 0 | 0 |

Newly verified **0**. All 21 prior trusted outcomes retain their tiers and deciding diagnostics. The four newly exposed barriers are:

| Function | Actual next barrier |
| --- | --- |
| `container_dev_init` | pointer_provenance: R3 pointer arithmetic on ptr_or_null_ prohibited, null-check it first |
| `trace_raw_output_iomap_readpage_class` | native_call_contract: native function trace_raw_output_prep requires a complete memory contract |
| `trace_raw_output_pstate_sample` | native_call_contract: native function trace_raw_output_prep requires a complete memory contract |
| `trace_raw_output_percpu_alloc_percpu` | native_call_contract: native function trace_raw_output_prep requires a complete memory contract |

The three `trace_raw_output_prep` contract failures remain owned by VERIFY/the Native-contract workstream. No contract is declared complete here. The pointer-provenance failure remains visible rather than gaining an unchecked pointer capability.

Remaining G roots:

| Function | Actual unresolved symbol |
| --- | --- |
| `entry_prepare` | `.str.36.11206` |
| `trace_set_options` | `.str.100.7538` |
| `tsx_parse_cmdline` | `.str.5.22545` |

[results.csv](results.csv) records all 28 before/after deciding barriers. [config.json](config.json) names the final immutable SDK, matched kernel, exact commands and raw production load rows. The canonical exporter rc 1 records the three preserved binding failures; actual verifier rejections remain trusted. This is a focused storage result, not a whole-class or whole-image verified-share result. No E9 refresh or `tools.eval measure` is run.

## Focused host and KVM checks

Extend the existing fixture with two distinct arrays on the same physical source line. Only the required function is retained in the original input; both native allocations remain in the oracle. The prior binder rejects this input with host driver rc **10**; the repaired binder recovers the array from its recorded type and bounds before byte validation. Its existing pooled-origin, same-extent ambiguity, partial-claim, duplicate-claim, wrong-position, mutation, changed-bytes, wide-element and named-object controls remain.

Two additional controls keep incomplete evidence conservative. A competing original claim uses a valid unspecified debug type and must continue to block recovery. The native fixture retains a competing variable and allocation but replaces its bound with valid incomplete-array debug metadata; recovery must refuse. The test asserts LLVM did not discard invalid debug info. An earlier type-null fixture did discard debug info and earns no credit for this control.

Final existing pytest/KVM node: **1 passed**, the existing marker warning, **51.81 seconds**. The original named-array `alias_step` runs ordinary verified BPF: **4096 comparisons, 0 errors**, against the native oracle. The differential adapter uses independent map storage. Anonymous identity/type recovery is checked on the host through the production binder; this is not in-place native/Linux object execution. No pytest node or full suite is added.

The final code is freshly rebuilt and replayed after preserving the old proof, retaining unknown evidence and fixing the type-index checksum lookup and standalone-header namespace errors caught by focused validation. Superseded trial receipts and SDKs remain diagnostic evidence; only the final arm supplies the result above.

## Limits and next

G falls again, from seven to three. Inspect the remaining exact-storage obligations, then continue E extents and offsets when this G count stops falling. Array shape cannot reconstruct absent original/native provenance or distinguish objects whose recorded origins and types remain identical. Byte equality is not a substitute for that identity.

Reclaimed **195219456 allocated bytes** after owned jobs completed: duplicate immutable source inputs, superseded affected compiler binaries, completed diagnostic/tool/verdict/Python caches and disposable guest filesystems. Preserve original inputs, final production binaries, final fixture inputs and raw receipts. No peer scratch was removed; own `/var/tmp` scratch is cleaned and remained below 15 GB.
