# BusyBox end-to-end measurement

**Canonical cohort:** 1,006 executed functions /106,793 events; committed Linux `6531fb1b5`. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261006-6531fb1b5/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Previous cohorts are historical; the latest completed execution below may use a previous cohort.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 21/992 (latest completed composition,c850/4b8b168e).**

Completed baseline:768 compiled/22 admitted+bound/21 exercised;4,973 compiled calls/zero fallbacks,BusyBox stdout identical,divergence-1. Gap1 is uncalled tracefs_d_revalidate;call share unmeasured. New1,006-cohort composition is unmeasured.

6531 re-pin,current unchanged768-object/source992 control:22 admitted/1 BTF-resolution/745 verifier-load;all768 cases complete,QEMU0,no console recovery. Missing fault0;only missing extern pcpu_block_refresh_hint. Permission241/container113/scalar67/terminal instruction111/old numeric BTF ID not FUNC35.

| First stage (current1,006 projection) | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 735 | permission239; container110; terminal instruction109; scalar67; BTF ID not FUNC32 |
| codegen | 145 | invalid inline-asm register/token39; call arguments37; stack22 |
| entry | 62 | nonstruct pointer result26; native BTF absent16; argument count14 |
| extract | 11 | unavailable native import11 |
| lower | 3 | invalid no_cfi record3 |
| resolve | 1 | missing native FUNC pcpu_block_refresh_hint |
| pending build | 27 | roots absent from retained source992 table |
| pending substitution | 22 | stock admitted;new composition unmeasured |

Projection selects979/992,excludes13,missing27:758 emitted/22 admitted. This is a retained-object projection,not a matching-source rebuild. First failures and excluded/missing names are retained per root.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 23 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 6 | native_kfunc_permission |

Same768 objects versusprevious c850 composed image:compiled768→768/admitted22→22;72 first outcomes change,zero pending comparisons;running change unmeasured. This minimal pin lacks cohort-generated authority/context wrappers,so no isolated registration gain is claimed. Rebuild the native composed variant through current C++.

Native/measure phases0;lossless four-vCPU/2GiB trace,12 asset hashes and1,006 exact rows checked. Native build/LTO hold kernel-build.lock,jobs2/link workers4 (observed five threads including main);all KVM hold kvm.lock. One owned Kbuild;completed temporary objects/guest copies retired.

Raw `results/m2-repin-6531-20261006.tar.gz` (current/report,projection/report,cohort,trace,native). Previous complete oracle `results/m2-unified-c850-20261006.tar.gz`. Removed Python snapshot0/82;none restored/copied/called. Arena compat isolates,not verifies.

Cohort publication now updates the STATUS input paragraph while preserving measured execution;57 reporting tests pass. [Handoff](REPIN.md) tells R/I/S/P/U/Q/V/LK the new path. Next:full current C++/1,006 build and unified BusyBox composition. [History](../../docs/history/m2-busybox-unified-rounds.md).
Active production round: R db39f5fc/6531/1,006;M2 consumer waits for its completion marker,then freezes exact objects and replays actual guest reports. Raw `results/m2-unified-6531-follow-20261006/`;no new execution count yet.
<!-- UNIFIED_ROUND_END -->
