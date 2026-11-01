# Retained units in runtime components

## Question

Can the existing runtime component compiler consume retained per-function compiler products, keep private bodies inside each holder and preserve discovered entry bindings without repeating Source extraction or lowering?

## Setup

The complete Native9 transaction remains failed before publication on the standalone private target `entry_prepare`. Its body-loading receipt and original stderr remain in `results/link-rung1-cursor-runtime/`. The preceding private-call closure repair is documented separately in `../private-conventions/analysis.md`; it does not prove full holder publication.

The shared component linker already accepts a function/unit TSV and `--compiled-units`, preserves generated helpers and checks separately compiled interfaces. The existing `compile_components` function now accepts that intake through `units` and `linker`. It composes each catalog component from retained lowered products, then uses the same optional storage binding, entry driver, component packager, production backend and transaction preparation. Original-source intake retains its existing extractor/lowering path. No second compiler, component planner, publication mechanism or source-selection filter is introduced.

Inputs must precede native import packaging: an explicitly bound `.ksyms` import retains its existing native boundary in the shared linker. Component membership and entry bindings still come from the compiler catalog. This step adds neither independent entries for private members nor permission to publish incomplete holders. Missing units remain actual compiler input failures, with diagnostics and no completed transaction plan.

Existing host tests exercise retained private members in holders, ordinary outside imports, multiple entry programs in one component, renamed functions and a missing-unit failure. Deliberately nonexistent source intake commands establish that the retained path does not replay extraction/lowering. No host item is added.

The existing KVM private-import check first retains its prior private-call preparation controls, then composes the caller and private member from their prepackaging products through the new intake. Only the caller enters its runtime binding plan. Final emission uses the qualified v6 backend, not the stock compiler used for host preparation diagnostics. The existing exporter loads/JIT-exports the actual component on Native49, and a second KVM execution compares the linked and native object outputs. Kernel, backend and exporter paths/SHA256 values are in `results/link-rung1-retained-components/cache-member-inputs.json`; exact locked commands are retained beside it. Each guest has 2048 MiB; frontend and host tooling are LLVM 18.

## Results

| Check | Result | Evidence |
|---|---|---|
| Existing host component and exact-callable controls, extended with retained intake | Pass | `results/link-rung1-retained-components/host-status.json`, `host.log` |
| Production private component load/export on Native49 | Pass | `results/link-rung1-retained-components/kvm-cache-members/guest-import-closure/export/` |
| Linked private-member execution versus native in KVM | Pass | `results/link-rung1-retained-components/kvm-cache-members/guest-import-closure/execution/`, `kvm-cache-members-status.json` |
| Attempted L1 check using older LIVEAOT fixture | Fails before publication with incompatible callable prototype (-91) | `results/link-rung1-retained-components/kvm/` |
| Current AOT51 image diagnostic and metadata retry | Both fail before publication with ENOENT; cause unresolved | `results/link-rung1-retained-components/kvm-current/`, `kvm-matching-lifetime/` |

The failed L1 attempts are preserved separately from the passing cache-member check. They used a prepared cached Linux `hex_to_bin` body and retained startup inputs. A current-image observer was built using the same configuration as Native49, without adding entry padding. The initial hypothesis that the resident startup helper was freed init text was false: actual ELF inspection shows `.text` and an AOT entry record. Refreshing Source-section metadata did not fix ENOENT. No compiler or verifier cause is inferred from those failures.

## Limits and conclusion

The retained-unit intake is implemented and passes host and production KVM component execution checks. It reuses the shared linker rather than reconstructing cached functions in another pipeline. Its successful KVM result proves load/export and linked execution, not kernel entry-replacement publication or restoration.

The complete runtime problem remains open. Full Native9 still fails before publication, and the additional AOT51 L1 diagnostics also failed. Applying complete compiler-derived holder bindings to the full retained body set, then proving output equality and restoration, is still required. No failed test is described as passing, and no full runtime retry or higher-rung runtime result is claimed.
