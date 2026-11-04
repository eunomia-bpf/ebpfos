# Optimized local-storage effect attribution

Raw: `results/sc-optimized-local-storage-20261009.tar.gz`. [Saved comparison and controls](sc-optimized-local-storage-20261009.tar.gz.inspection.csv) preserves the commands, per-function attribution, diagnostic attempts, compiler-source rule and prior report. [Original CSV companions](INDEX.md) retain the earlier extracted tables. This is a review of saved evidence; no compiler, verifier or guest is launched.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Complete optimized debug address declarations use the existing allocation/type storage proof | 0 credited | Previous host analysis fails the positive control; repaired static/indirect controls pass. Stock WK admission pending; native/BPF differential not executed |

## Current result and open problems

The comparison CSV records fewer unattributed writes and the per-function CORE changes. These are effect-description improvements, not admissions. The [later site-identity correction](sc-optimized-local-storage-site-counts-20261009.tar.gz.md) supersedes its initial resolved/new-site interpretation: `print_worker_info` and the bitmap writers retain refined descriptions of existing uncertain sites, not new write sites. The original summary remains historical evidence in CSV. No field set closes; APIC and clock-source obligations remain open.

The saved source recognizes whole-storage `dbg.declare`, assignment-tracking addresses and optimized `dbg.value` only when its complete expression dereferences the exact allocation address. It requires one constant allocation in the native address space and matching native storage/type views. Fragments, adjusted addresses, conflicting descriptions and ordinary pointer values do not establish whole pointee storage. The CSV preserves the original source lines and inspected local layouts.

Saved checks retain native field identities, targets/prototypes, uncertainty, nullable values, source producers, call identities/targets/closure flags, object residence and parameter contracts. Writer publication expands for `struct callback_head.func`; call effects also change. The comparison is not a claim that every output is identical. Dispatches and specializations remain unchanged.

The first attempt failed before opt execution because its plugin build was still running. A comparison script separately used `field` instead of the actual `name` key. Both failed attempts remain in the CSV alongside successful canonical verification and merged-product host build. The previous object-type control exits with failure; its optimized-storage outputs remain separate from the repaired passing control.

Canonical IR/BTF were read in place. Assembly lifting references the identical pre-existing P ELF before/after, which differs from canonical native vmlinux; no execution or admission is attributed to that image comparison. Saved baseline/candidate identities and WK compiler gains/losses remain scoped to those historical inputs. The WK delta is a separate multi-rule compiler comparison, not isolated admission credit for this rule. Kernel boot, BusyBox, whole-image stock admission and native/BPF differential remain unestablished here.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `f36f4477`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
