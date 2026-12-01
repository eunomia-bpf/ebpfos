# Nullable borrowed pointer results

## Question and generic mechanism

Can a compiled global return NULL or an input-relative pointer while preserving the caller's original capability? This extends the existing T borrowed-result protocol. The production frontend derives ret:arg_or_null:<formal>:<signed offset> when every source return is either NULL or the same formal at the same constant displacement. PHI/select alternatives must agree. Mixed origins, loaded pointers, local storage and unknown displacement receive no inferred obligation; compilation and verification still decide their outcome.

The shared BTF decoder carries the nullable alternative through argument preparation, liveness and cold Native publication. Every non-NULL callee exit must satisfy the existing immutable input witness: exact identity, pointer type, memory/BTF description, offset, reference, stability and lifetime. A NULL exit contributes no pointer capability. At a global call the result preserves the actual caller capability and receives a fresh null-test identity, so testing the optional result cannot refine the original argument.

The ordinary verifier represents nullable base pointers at zero offset. Interior nullable call results retain refusal rather than dropping their displacement or enlarging bounds. Nullable code-pointer calls and helper-specific callback result protocols remain unsupported. The mechanism applies automatically by source and BTF facts, with no production function-specific rule or annotation. It adds no ordinary-path instruction, helper, wrapper or permission check, weakens no typed-store or lifetime rule, and moves no verifier rejection to Native.

## Paired setup and qualifications

Both arms attempt all 66 original passing Native49/AOT51 return_abi roots. They use the same frozen lowered inputs, current shared packaging, Native49 type/object inputs and common candidate kernel. The two production frontends come from the same current source capture, differing only in nullable result derivation. Their complete preprocessed sources and binaries are retained. All 66 emitted objects have byte-identical executable sections across the two arms.

[config.json](config.json) records the exact binaries, inputs, build/preparation/replay recipes, source capture, common image and load receipts. Main at capture was c9fa26168d; main continued advancing during the job. Kernel base was b9f8b0f37. The kernel build also contained peer private-entry/task-rule, slot and verifier read-bound drafts. They remain excluded from this commit. The before-build and publication patches are retained; peer untracked headers were captured at publication, and that later capture is not a source identity proof for every compiled object. Both class arms use the same retained image, so those drafts are common to the controlled frontend comparison.

The focused nullable check separately offers the same candidate-emitted controls to the preceding retained subobject image and the new image. That comparison demonstrates the composed protocol on the qualified shared kernel context; it is not claimed to isolate every peer kernel delta. No whole-image AOT build, new rung, tools.eval measure or global M2 share is reported.

## Whole-class outcome

| Outcome | Before | After |
| --- | ---: | ---: |
| Canonical roots attempted | 66 | 66 |
| Verified | 8 | 8 |
| Trusted | 56 | 56 |
| Pipeline failures | 2 | 2 |
| Native | 0 | 0 |
| Return-exit refusal | 40 | 34 |
| Native entry ABI publication refusal | 6 | 12 |
| Source-extern refusal | 10 | 10 |

**Newly verified: 0. Lost verified: 0. Six return exits clear their barrier and next fail Native publication with -EPROTOTYPE (-91).** They are bpf_iter_num_next, next_zone, devinfo_start, devinfo_next, tty_ldiscs_seq_start and tty_ldiscs_seq_next. Every one has a successful processed-instruction summary before the publication failure; config.json records those six exact receipts and instruction counts. This is barrier progress, not six admissions.

The frontend derives eight nullable contracts. The other two, int_seq_start and int_seq_next, retain their existing source-extern refusal and receive no target-barrier credit. Native publication's extent/type requirements remain intact; this step does not bypass them to obtain admissions.

Six compressed load CSVs contain all 132 canonical attempts, with 64 paired normal tier verdicts and two paired pipeline failures. The wrapper reports an incomplete-export status for a batch, but all roots have deciding load receipts; no missing attempt is silently credited. dynptr_type_str and pnp_resource_type_name retain source-extern rejection followed by trusted ENOENT. Raw no_diagnostic with verified_error=-91 is normalized to native_entry_abi, retaining the original label and error code. [class-results.csv](class-results.csv) preserves every root; [results.csv](results.csv) records the aggregate outcome.

## Focused validation

The existing host item passed: one item, 46.47 seconds. It covers automatic nullable derivation, disagreement between origins, idempotence, unchanged executable IR and restoration of both strict and nullable pointer result types from the retained original ABI. No host item was added.

The paired nullable KVM item passed in 203.85 seconds: 18 actual loads. Before, both positive programs are refused; after, they load normally and execute the input and NULL alternatives with results 7 and 8. Seven controls remain refused in each arm. Candidate diagnostics specifically confirm wrong origin, wrong displacement, conflicting strict/nullable contracts, unchecked NULL use, a write into a read-only map, an out-of-bounds map read and an unsupported nullable interior result. Fixture annotations declare test domains or intentionally wrong obligations, not canonical function exceptions.

The existing borrowed-result and Boolean KVM items also passed on the candidate image: two items, 78.56 seconds, 14 loads and seven executions. They retain five borrowed-result successes, seven provenance/bounds/lifetime refusals and both Boolean values. Total focused checks this turn: 32 loads and nine executions. The kernel build passed; the owned source patch passes checkpatch with commit-message/signoff checks excluded. Full make test was not run.

## Cleanup and next step

All owned builds, replays and tests finished. Memory was checked before the heavy kernel build (25 GiB available); only one owned kernel build ran. Preparation uses two workers and class guests use 2048 MiB with the existing shared guard. Composing regressions waited until 12 GiB was available. No other workstream's jobs or scratch were stopped or removed.

The previous VABI scratch was already absent when this turn began. After completion, no process FD/cwd/executable or prepared payload depended on /var/tmp/vabi-nullable; the completed directory was removed. **Reclaimed this turn: 801161216 allocated bytes.** Earlier-turn deletion and eviction losses are excluded. Reusable VABI inputs are 9.3 GiB, below 15 GiB; named images, binaries, prepared inputs, archived sources and deciding receipts remain.

This T step reduces its target refusal count despite zero newly verified roots, so it is landed for composition. The next T boundary is the six exposed Native publication failures, coordinating enclosing/object scope work with VPOINTER and leaving general Native effects with VERIFY. C remains open; this turn does not rerun or add credit to its earlier 7 -> 7 / 310 result. Variadic work stays stopped.
