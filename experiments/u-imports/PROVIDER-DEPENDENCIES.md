# Compiled provider dependencies (2026-10-06)

The C++ cut now follows already admitted dependencies of a selected compiled
provider, through direct calls, local helpers and callback inventories. A
dependency first visited as native is promoted when a provider reaches it;
the old native binding is removed. Rejected and unmeasured dependencies retain
their native cut. The regression covers both traversal orders and a rejected
dependency. Every resulting importer still needs fresh stock admission.

The measurement activates provider binding on the pinned 981-root
`20261005-9acfc86b3` cohort. It reuses the COMMON-registration image and frozen
LLVM 18.1.3 recipe from `REGISTRATION-COMMON.md`, rebuilding 54 affected roots
and retaining the other 927 outcomes and exact objects. Both real KVM guests
held `kvm.lock`, with four vCPUs and 2 GiB. No kernel or verifier change was
made in this step.

| Matching image and cohort | Before binding | Provider binding |
| --- | ---: | ---: |
| Compiled | 756 | 756 |
| Stock admitted | 21 | 23 |
| Loaded and bound together | 21 | 23 |
| Clean composed and exercised | 20 | 21 |
| First native-kfunc permission failure | 221 | 220 |
| First typed-container-offset failure | 115 | 115 |
| Distinct-kfunc-call limit failure | 16 | 16 |
| KOperation permission failure | 3 | 3 |

`can_vma_merge_left` and `can_vma_merge_right` newly pass and execute, with
30 and 18 compiled calls. Their `is_mergeable_anon_vma` helper now runs as a
linked body; its separate published entry had five calls before and none in
this run. The other uncalled entry is `tracefs_d_revalidate`. The clean entry
count therefore rises by one. All 23 admissions were substituted together;
5,572 compiled calls, zero fallback calls, identical BusyBox output and first
divergence -1 were recorded. Call-total variation is not a compiler gain.

The selected manifests gain 58 compiled-provider edges. Native candidates
fall from 20,534 to 20,480: copying providers exposes four new native edges.
These are static binding counts, not measured D_L. Eleven of the 16 call-limit
roots have provider edges, but all 16 still exceed the unchanged limit. This
cohort exposes no additional admitted dependency below the initially selected
providers, so the transitive rule has no extra edge or admission gain here;
the measured gains come from activating the existing provider cut. The host
regression verifies the deeper-dependency correction separately.

`proc_pid_lookup` changes its first diagnostic from an unclassified verifier
failure to denied `find_task_by_pid_ns`, accounting for the permission count's
net reduction of one rather than two. No prior admission is lost.

Raw build, stock-load, composed guest and per-root reports:
`results/u-provider-bind-20261006.tar.gz`. Compiler identities are the frozen
config and split source/binary hashes in `inputs.json`; the reporter's shared
checkout revision is not the identity of every frozen compiler pass. This
does not update the newer 992-root canonical baseline. Static source linking
is not a call between independently loaded components; arena compat isolates,
not verifies. Next: typed/trusted native arguments and the remaining lifetime
and effect contracts, followed by container provenance.
