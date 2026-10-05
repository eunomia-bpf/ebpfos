# BusyBox end-to-end measurement

**Canonical cohort:** 1,008 executed functions /107,116 events; committed Linux `09ec4fd40`, LLVM18.1.3. [Table](canonical-executed.tsv),[inputs](canonical.json): `/workspaces/canonical/20261005-09ec4fd40/` retains matching image/IR/map/BTF/config,compiler table,encoder dependencies and lossless four-vCPU KVM trace. Current L1 fault/lease/pointer-return storage binding;9,517 native VARs. Previous990 cohort archived;active frozen rounds keep their original identities.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 18/1,062 (latest completed R/array comparison, compiler `49127d63`).**

21 admitted objects loaded and bound together;18 exercised /2,739 compiled calls /zero fallbacks. Three uncalled bindings excluded. BusyBox stdout identical,divergence-1;call share unmeasured. Supporting791 compiled/21 admitted. No composition on the new1,008 pin yet.

| First stage (completed1,062 round) | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 768 | native permission263; container offset127; instruction at log end120; scalar dereference74 |
| codegen | 180 | invalid inline-asm register/token50; call argument limit40; BPF stack limit21 |
| entry | 76 | nonstruct pointer result29; native BTF absent18; argument count18 |
| extract | 12 | unavailable native import12 |
| lower | 3 | invalid no_cfi record3 |
| resolve | 2 | missing extern VAR2 |
| workload | 3 | binding not exercised3 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 25 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 8 | native_kfunc_permission |
| __static_call_return | 6 | unavailable_native_import |

Paired I→R on the same1,062 roots and byte-identical native image:compiled791→791/admitted19→21/clean running16→18. Four C++ inputs differ(machine,lifter header,BTF types,loops);no isolated per-pass gain. I's completed control also retained. These are real entries;no probe/census headline.

Current09ec stock reload of all791 R objects:21 admitted/three resolve/767 verifier-load;complete four-vCPU/3GiB KVM,QEMU0. Missing fault failures0;remaining VARs __end_rodata,__per_cpu_start and FUNC pcpu_block_refresh_hint. Permission249/container122/instruction at end113/scalar68/KOperation50. Same admission names as R;no new-pin composition claimed.

Current1,008 projection:996/1,062 rows joined,66 excluded/12 missing;752 emitted/19 admitted. Stages:load730/codegen162/entry68/extract11/lower3/resolve3/pending build12/substitution19. Permission235;hubs spinlock23/kmemcache9/irqsave6. Full missing/excluded lists retained;projection is not a matching-source rebuild. Same-object636e→09ec counts791→791/21→21;16 raw first-reason details change,admission names unchanged. New-pin composition unmeasured.

Frozen990 unified round remains active in `.build/m2-unified-636e/`,raw `results/m2-unified-636e-20261005/`;compilerd3d7c33a/kernel636e/metadata498d8caf. Component compilation running;this round is not relabeled after repinning. Next:complete it as a frozen comparison,then prepare the published1,008 cohort with newer proof landings.

Archive-aware snapshot orchestration fixes the observed producer-cleanup race;one sequential binary-object pass avoids repeated gzip decompression. Raw `results/m2-r-array-control-20261005.tar.gz` and `results/m2-i-array-control-20261005.tar.gz` retain actual logs,inputs,per-root outcomes,paired changes and commands. No removed Python restored/copied/called(0/82);no source/IR parsing. Default table path tests:2 pass.

Refresh now recreates retired native sources from committed git and the retained config;actual09ec build/IR/map and trace/load pass. Raw `results/m2-repin-09ec-20261005.tar.gz`. Retired completed636e source snapshots;encoders and active native builds retained. Completed guests/objects retired,evidence compressed,large assets on PVC. Arena compat isolates,not verifies. [Handoff](REPIN.md),[history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->
