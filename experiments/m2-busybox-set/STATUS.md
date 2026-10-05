# BusyBox end-to-end measurement

**Canonical cohort:** 990 executed functions /107,309 events; committed Linux `636e0e8a3`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-636e0e8a3/` retains matching image/IR/map/BTF/config, compiler table, encoder dependencies and lossless four-vCPU KVM trace. Current L1 fault/lease/publication retry; 9,517 native VARs. Previous1,062 cohort remains a frozen comparison.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 18/1,062 (latest completed R/array comparison, compiler `49127d63`).**

21 admitted objects loaded and bound together;18 exercised /2,739 compiled calls /zero fallbacks. Three uncalled bindings excluded. BusyBox stdout identical,divergence-1;call share unmeasured. Supporting791 compiled/21 admitted. No composition on the current990 pin yet.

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

Current636e stock reload of all791 R objects:21 admitted/three resolve/767 verifier-load;complete four-vCPU/3GiB KVM,QEMU0. Missing fault failures0;remaining VARs __end_rodata,__per_cpu_start and FUNC pcpu_block_refresh_hint. Permission249/container122/instruction at end113/scalar68/KOperation50. Same admission names as R;no new-pin composition claimed.

Current990 projection:988/1,062 rows joined,74 excluded/two missing;745 emitted/20 admitted. Stages:load722/codegen161/entry68/extract11/lower3/resolve3/pending build2/substitution20. Permission233;hubs spinlock23/kmemcache9/irqsave6. Against prior retained projection:emitted741→745/admitted18→20;execution unmeasured. Projection is not a matching-source rebuild.

Current990 unified round remains active in `.build/m2-unified-636e/`,raw `results/m2-unified-636e-20261005/`;compilerd3d7c33a,metadata498d8caf,retained encoder. Native variant built successfully;component compilation running. Next:finish its all-admitted composition,then measure newer proof landings with the same active native variant.

Archive-aware snapshot orchestration fixes the observed producer-cleanup race;one sequential binary-object pass avoids repeated gzip decompression. Raw `results/m2-r-array-control-20261005.tar.gz` and `results/m2-i-array-control-20261005.tar.gz` retain actual logs,inputs,per-root outcomes,paired changes and commands. No removed Python restored/copied/called(0/82);no source/IR parsing. Default table path tests:2 pass.

Retired completed M2 Kbuild/source snapshot(~2.4GB);encoder libraries needed by R retained. One active native variant;completed guest/object copies removed,evidence compressed,large images/IR on PVC. Arena compat isolates,not verifies. [Handoff](REPIN.md),[history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->
