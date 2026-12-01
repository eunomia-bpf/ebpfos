# Materialize logical Boolean return values

## Question and generic repair

Can the BPF emitter preserve the logical i1 return operation when Native source range metadata lets SelectionDAG return a loaded byte directly? In the canonical failing bodies, the source loads a Boolean byte with range [0,2), compares it against zero, and returns zeroext i1. The old emitted body is just a byte load into R0 followed by exit. The verifier sees an actual byte in [0,255]; it correctly refuses to invent a Boolean value proof from source metadata.

The existing scalar-result emission module now materializes nonconstant logical i1 returns as a register bit operation. It applies to every such definition and return, independently of function identity, source type name, binding point or object. Constants remain unchanged, existing logical-bit materializations are reused, wider result types are unchanged, and musttail adjacency is preserved for LLVM to decide emission. The operation runs after source-contract derivation so physical emission does not alter the source effect/constructor analysis.

This computes the existing logical result in its physical register. It adds no branch, helper call, runtime permission check, wrapper or caller precondition. Source range/debug metadata and BTF remain intact. The kernel's zero-or-one check is unchanged and must prove the emitted instructions. There is no function-specific production annotation, typed-store or lifetime relaxation, scalar-to-pointer capability, or Native promotion.

## Paired setup

The whole original return_abi cohort contains 66 canonical roots from passing Native49/AOT51. Both arms reuse the same retained lowered inputs, current census packaging and the same already qualified returned-subobject kernel. Fresh baseline and candidate production frontends differ by the logical-return emission rule; no kernel rebuild or whole-image build was needed.

[config.json](config.json) records the exact retained binaries, source inputs, common kernel/config, preparation recipe, load receipts and shared-tree limits. Main at compiler baseline capture was 01ca3d76ee. Both frontends link the existing modified LLVM BPF target archive with LLVM 18.1.3. Main continued advancing while the experiment ran. This is a selected class replay, not a new rung or six-number measurement, and tools.eval measure was not run.

The tested shared frontend also contains the other workstream's musttail repair in native_scalar_results.h and its associated existing control changes. Those foreign hunks are excluded from this commit. Kernel verifier.c and entry-slot drafts are preserved; this step makes no kernel source or gitlink change. The common retained image and its exact build qualifications are recorded in the preceding subobject report.

Executable-section comparison finds four changed objects and 62 unchanged objects. The four are btf_is_kernel, ring_buffer_time_stamp_abs, get_cache_aps_delayed_init and pci_msi_enabled. The latter two still encounter their existing source-extern refusal; changing an object is not verification credit.

## Whole-class outcome

| Outcome | Before | After |
| --- | ---: | ---: |
| Canonical roots attempted | 66 | 66 |
| Verified | 6 | 8 |
| Trusted | 58 | 56 |
| Pipeline failures | 2 | 2 |
| Native | 0 | 0 |
| Boolean return rejection | 2 | 0 |
| All return-exit rejections | 42 | 40 |
| Native entry ABI publication failure | 6 | 6 |
| Source-extern refusal | 10 | 10 |

**Newly verified: btf_is_kernel and ring_buffer_time_stamp_abs. No verified root was lost.** Both clear the Boolean barrier and reach actual verified Native-entry receipts; neither exposes a further rejection on this replay. Six compressed load CSVs account for 132 canonical attempts, with 64 paired normal tier verdicts and two paired pipeline failures. [class-results.csv](class-results.csv) preserves every root; [results.csv](results.csv) records the aggregates.

The remaining 40 pointer/result exits, six Native entry failures and ten source-extern refusals are unchanged. dynptr_type_str and pnp_resource_type_name retain their source-extern rejection followed by trusted ENOENT; they remain explicit pipeline failures. The extract normalizes raw no_diagnostic with verified_error=-91 to native_entry_abi and keeps the raw label. A batch return code caused by those known pipeline failures is not reported as an all-pass result.

## Validation and remaining ABI evidence

The existing focused host item passed: one item, 8.95 seconds. It checks materialization, idempotence, retained source metadata, constants, wider scalar types, non-BPF inputs and musttail preservation. No host item was added.

The new registered Boolean value KVM check passed in 12.79 seconds. Each production frontend loads and executes both valid Boolean values, producing 0 and 1: four successful executions total. These are functional regression controls, with no new focused admission credit. The canonical replay above supplies the actual Native-boundary before/after proof. The source fixture uses ordinary valid Boolean objects and no production-specific result annotation.

Earlier synthetic controls revealed two distinct setup limits. A standard BPF frontend fixture already materialized its Boolean and admitted before the repair. A Native-style zeroext fixture then failed on the separate caller obligation, R0 native input has only its low 8 bits initialized, before reaching independent callee proof. An intermediate IR-shape assertion was also a setup failure. Those receipts and a compressed Native-style input/source extract remain under results/vabi-return-boolean-2026-11-03. None contributes a new verified root, a canonical successor count, or claimed execution success. The temporary fixture adapter is not part of the landed tests.

The narrow caller-prefix issue remains an explicit T composition limit to coordinate with the existing scalar-result/ABI owner. This callee repair does not broaden Native effect contracts or claim all callers, callbacks or return protocols are closed. VPOINTER's argument/enclosing-object work and VERIFY's Native effects remain separate.

## Cleanup and scope

All owned builds, tests and replay jobs completed. Selected preparation and KVM were small bounded jobs; guests ran one at a time with 2048 MiB and the shared launcher guard. No job expected above 8 GiB or second kernel build was started.

Removed completed /var/tmp/vabi-boolean scratch, the unused pre-placement candidate preparation/compiler, and superseded orchestration. Process references and final prepared-input scratch dependencies were empty. **Manually reclaimed this turn: 227737600 allocated bytes.** Earlier-turn reclamation is excluded. Reusable VABI inputs are 8.8 GiB, below 15 GiB; the deciding binary pair, final prepared inputs, receipts and named kernel remain. No other workstream's scratch or work was removed.

This is one composing T step: Boolean refusals 2 -> 0 and verified 6 -> 8 / 66. It does not complete C/T, establish the conditional freeze estimate or publish a whole-image M2 share. Next are remaining return protocols, including the separate call-side ABI evidence, coordinated with the pointer, scope and scalar-result owners.
