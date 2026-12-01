# Native publication of proved borrowed subobjects

## Question and repair

Can an independently verified input-relative pointer result cross the Native entry boundary when it designates a complete subobject of its declared input? This continues [the borrowed-result step](../2026-11-03-vabi-argument-results/analysis.md). That step reduced global return exits 52 -> 42 and verified 1 -> 3 / 66; eight cleared exits next encountered the Native publication gate.

The shared cold layout matcher now walks actual Native BTF struct members and fixed-array elements at the independently verified byte displacement. The complete result must fit within the declared input object and resolve to an exact matching subobject type. Aggregate const, volatile and restrict qualifiers are inherited and preserved. Bitfields, arbitrary interior bytes, enclosing displacements, incomplete/flexible storage, pointer traversal and unproved union-member selection grant no result authority.

The existing result-origin verifier still proves every exit, preserves the caller's capability, and checks bounds, type flags, reference identity and lifetime. This repair changes the cold Native publication check shared by direct entries and owned operation tables. It adds no ordinary-path instruction or wrapper. There is no function-specific production annotation or selection rule, no scalar-to-pointer grant, no weakened typed store or scope rule, and no reassignment of a verifier refusal to Native.

The Native result's real subobject replaces the previous identity-only restriction. Its authority comes from the existing Native input object, not a newly assumed allocation, larger enclosing view or provider effect. VPOINTER's latest E work concerns original argument/enclosing-object contracts; those contracts are preserved. VERIFY's Native effect/call-contract work is unchanged. This step takes the returned-view publication mechanism rather than either owner's broader mechanism.

## Paired setup

All 66 original passing Native49/AOT51 return_abi roots were freshly offered in each arm. Frozen lowered source inputs are reused from the preceding experiment; current shared-main production codegen and census frontends re-emit and prepare them once. Both arms use these identical BPF objects, frames, pools and plans. The only controlled kernel rule change is the returned-subobject publication rule.

[config.json](config.json) names every retained input, tool, image and raw receipt. Main at start was 57f091f245; production frontend build recorded d5834564fb; the prepared-input snapshot recorded 023c11132f. Shared main continued advancing during the experiment. These are exact class-replay contexts, not a new complete rung or six-number measurement. The LLVM frontend uses the existing modified BPF target archive under /workspaces/asm-inputs/build with LLVM 18.1.3; no alternate compiler pipeline was introduced.

The candidate kernel was built from 24aa2544af plus this repair and preserved peer drafts. The tested Makefile.btf draft is byte-equivalent to the later committed f71bc1cf9 fix. The existing function_entry_slots.h peer edit is retained in the tested-context patch and excluded from this commit. A separate peer verifier.c edit at 00:32:48 UTC arrived after the candidate image was built and is excluded from both this commit and that image. Retained images, exact configuration and the peer patch make this build qualification explicit.

## Whole-class result

| Outcome | Before | After |
| --- | ---: | ---: |
| Roots attempted | 66 | 66 |
| Verified | 3 | 6 |
| Trusted | 61 | 58 |
| Pipeline failures | 2 | 2 |
| Native | 0 | 0 |
| Native entry ABI publication failure | 9 | 6 |
| Global return exit rejection | 42 | 42 |
| Source-extern refusal | 10 | 10 |

**Newly verified: btf_get_name, btf_header and from_mnt_ns. No verified roots were lost.** All three cleared the target barrier and reached actual verified tier receipts. There are 64 paired normal tier verdicts and two paired pipeline failures. The six compressed load receipts contain 132 canonical attempts. [class-results.csv](class-results.csv) preserves every deciding row and raw diagnostic class; [results.csv](results.csv) records the aggregates.

The generic raw classifier calls the -EPROTOTYPE entry failures no_diagnostic. The extract labels verified_error=-91 as native_entry_abi while keeping the raw class. No silent diagnostic is treated as verification. Initial batch orchestration returns 1 because the two known pipeline failures remain; the completed replay still accounts for every planned canonical root in each arm.

Six Native entry failures remain: I_BDEV and shmem_get_offset_ctx require enclosing authority; backing_file_user_path and virtqueue_get_vring extend beyond their declared Native input objects; put_dec_full8 needs a real larger-buffer result contract; stack_type_name retains its prior read-only publication mismatch. These are residuals, not new admissions. The 42 other return-exit rejections and ten source-extern refusals are unchanged. dynptr_type_str and pnp_resource_type_name still reject the source extern and then fail trusted binding with ENOENT; both remain explicit pipeline failures.

## Focused validation and resources

The existing focused host item passed (1 item, 11.28 seconds). It now also checks nested fields, fixed-array elements, inherited const, wrong offsets, cross-object spans, pointer traversal, bitfields, flexible/incomplete storage and union-member refusal. The host item count is unchanged.

The existing argument-result KVM check passed on the candidate (12 actual loads, 27.42 seconds): five accepted controls executed with the expected values and seven negative controls stayed refused. The paired canonical replay additionally exercises the actual Native publication boundary, including the three successful subobjects and six remaining entry failures. The class replay took 254.89 seconds including a launcher memory wait; largest individual child RSS was 472272 KiB, not an aggregate job peak. Kernel build passed, final checkpatch has zero errors/warnings, and no full make test or tools.eval measure ran.

Memory was checked before the large kernel build, and only one VABI kernel build ran. The completed kernel image, BTF image and config were copied to durable inputs before retiring the build tree. Long-lived terminal loss did not stop that build; its surviving owner was checked rather than duplicated.

I initially applied the 12 GiB start threshold to every replay, although the maintainer's condition is jobs expected above 8 GiB. The idle wait issued no loads and was retired. This selected replay uses one 2048 MiB guest and an 8679360-byte prepared payload, so it ran through the shared launcher's existing 6 GiB guard. That guard was preserved. The completed focused check was not rerun or counted twice. No other workstream's job, scratch or runtime configuration was changed.

Removed the completed owned kernel build and remaining /var/tmp/vabi-subobject scratch after checking process references and prepared-input dependencies. **Manually reclaimed this turn: 782209024 allocated bytes** (769810432 build tree plus 12398592 remaining scratch). Earlier-turn cleanup is excluded. Raw deciding receipts and named reusable inputs remain; reusable VABI inputs stay below 15 GiB.

## Scope and next step

This is one composing T repair: target Native entry refusals 9 -> 6 and verified 3 -> 6 / 66. It does not complete C or T, establish the conditional freeze estimate, or change M2's whole-image share. C's previously landed 7 -> 7 / 310 and callx 96 -> 96 were not rerun or newly credited here.

Next work remains returned enclosing/buffer views and other result protocols, composed with the existing E/P and storage owners. The unchanged source-extern and Native effect mechanisms remain with their owners. Progress is judged by both the target barrier and full admissions, not by a zero-gain-only switch rule.

Published kernel implementation: `b9f8b0f3790a234ca5f596d941e75be8914ee5aa`, pushed before the parent gitlink.
