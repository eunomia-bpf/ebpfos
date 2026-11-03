# Independent result review

Fresh read-only reviewer uc2_bug_result_review recomputed the raw matrix, source direction, emitted payload/relocation equality and terminal diagnostics without a desired verdict.

- Run status: valid, bounded. All 103 preserved pairs/206 versions attempted; 204 packaged/exported and two compiler stops. Known verified controls pass before/after; complete marker, launch 0 and no guest warnings. No buggy version is published or invoked.
- Tested hypothesis: inconclusive for defect-selective rejection. 33 binding stops, 149 zero-instruction verifier refusals, 20 instruction-verifier refusals and two normal admissions. Zero old-refused/new-admitted pairs.
- Research value: supporting. Actual logic bug in ring_buffer_iter_dropped admits normally. Effects refuses both regression and fix directions, demonstrating incompatibility rather than selective bug recognition.
- Paper impact: mechanism/workload boundary. Either-side verifier reach 86 pairs / 65 fixes; both-side 85 pairs / 64 fixes. Only 50 metadata-complete fixes have every selected root reach the verifier on both sides. No complete multi-root fix fully admits.
- Next paper decision: retain limitations and the logic counterexample; claim neither a bug-catch rate nor successful fix deployment.

Additional checks: 20 of 102 emitted pairs have identical allocatable payloads and normalized relocations; structural equality is not complete semantic equivalence. Instruction-level refusals include 11 missing native-memory contracts, 4 nullable-pointer arithmetic, 2 typed ranges, 2 field-authority and 1 scalar-memory access. They are not all the early contract warning printed in the verifier log. Ring-buffer old dropped() reads then clears missed_events; new only reads, with related reset/advance changes and incomplete fix footprint. 21 original fixes lack paired snapshots; preserved data is patch-projected, not full historical trees. All 206 extractor manifests contain exactly the selected root.

Reviewer correction applied: original study index 65 (SysRq dispatch) is logic_or_policy, because the missing dispatch is the defect even though its patch changes an unlock helper. The collection includes compatibility/features/refactors and is not 100 homogeneous safety bugs.


## Final admission-repair result review, 2026-11-03

Fresh read-only admit_result_review independently reproduces the final production before/after103-pair rows: post-fix verifier1/1, verifier+effects1/1, binding18/9, instruction refusal44/51, zero-instruction refusal29/31, frontend/backend11/11, defect-attributed verifier catches0/0. It checks all183 packaged cells' matching inputs/native inventories/target arguments, both effects executable identities, both positive controls, all markers and absence of kernel warnings. Only87 normally admits in both halves; fixed effects allow and regression effects refuse. No old body executes. Earlier code blockers (catalog precedence, reuse bypass and frozen CLI breakage) are resolved through the original --imports API. Production growth is proportionate, with no duplicate permission rule. Verdict: valid and complete for this repair, zero admission gain; keep the prototype15-to5 separate from the final18-to9.

## Source declaration repair review, 2026-11-03

A fresh independent admit_source_result_review reviewer reports no code or evidence blocker. It reproduces all 206 rows and 183 raw packaged receipts per arm, post-fix verifier/effects admission 1/1 in both arms, precheck refusals 27 to 20, instruction refusals 55 to 62, binding 9 and compiler stops 11. Seven fixed versions advance; old versions additionally advance at pair 23. Defect-attributed verifier catches and admission gains/losses are zero.

It checks byte-identical C inputs, driver, effects tools and kernel, normalized package arguments and native inventories, the two-tool-only compiler delta, explicit verified tiers, guest controls/markers and no recorded kernel warning. The actual futex root IR is unchanged. The reviewer confirms the declaration reader preserves original authority and adds no runtime checks or permission fallback. The historical getter diagnostic is inapplicable to the current image; mixed-SDK crashes are excluded. Verdict: the metadata repair is supported, but the broader admission and whole-image share objective remains unmet. Subsequent call-restorer work is a separate problem.
