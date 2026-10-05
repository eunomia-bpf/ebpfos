# BusyBox end-to-end measurement

**Canonical cohort:** 990 executed functions /107,309 events; committed Linux `636e0e8a3`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-636e0e8a3/` retains matching image/IR/map/BTF/config, tool snapshots and lossless four-vCPU KVM trace. Current L1 fault/lease and direct-slot publication-retry services; 9,517 native VARs /ten DATASECs. Previous 1,062 cohort archived; I/R's frozen array rounds keep their original identities.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 16/1,009 (latest completed R/dd9 round, compiler `eb543980`).**

18 admitted objects loaded and bound together; 17 exercised /2,099 compiled calls. One function with17 fallbacks and one uncalled binding excluded. BusyBox stdout identical, divergence -1; call share unmeasured. Supporting counts761 compiled/18 admitted. No composition on the new pin yet.

Current canonical stock-load projection:985/1,009 producer rows joined,24 excluded/five missing;741 emitted/18 admitted. Full missing/excluded lists retained. No fresh matching-source rebuild.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 720 | native permission232; container offset117; instruction at log end107; scalar dereference65; KOperation permission48 |
| codegen | 161 | invalid inline-asm register/token52; call argument limit37; BPF stack limit22 |
| entry | 69 | nonstruct pointer result26; native BTF function absent18; argument count15 |
| extract | 11 | unavailable native import11 |
| lower | 3 | invalid no_cfi record3 |
| resolve | 3 | missing extern VAR2; missing extern FUNC1 |
| pending build | 5 | no retained compiler outcome |
| pending substitution | 18 | stock admitted, execution unmeasured |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 23 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 9 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 6 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |

Full761 unchanged objects:18 admitted/three resolve/740 verifier-load, complete four-vCPU/3GiB KVM,QEMU0. Against preceding array pin:compiled761→761/admitted18→18,zero changed per-root outcomes; fault resolution failures0. Missing VARs:__end_rodata,__per_cpu_start; FUNC:pcpu_block_refresh_hint. Actual service and KOperation IDs unchanged. New-pin composed movement unmeasured; latest completed clean count remains16.

Refresh now selects retained encoder libraries beside the supplied pahole, addressing the observed stale-libdwarves recipe difference. Native image and IR use frozen498d8caf metadata and private patched paholev1.31; LLVM metadata counts10 scalar declarations/122 aggregate declarations/58 narrowed definitions agree. [Handoff](REPIN.md) includes the retained encoder wrapper and dependencies.

Raw `results/m2-repin-636e-20261005.tar.gz`:commands,build/trace/feature/load logs,inputs,per-root outcomes,clusters and comparisons; images/large IR only on PVC. Removed Python paths0/82; none restored/copied/called. Obsolete census launchers remain retired. Reporting tests:54 pass.

Arena compat isolates,not verifies. [History](../../docs/history/m2-busybox-unified-rounds.md). Current990 unified preparation: `.build/m2-unified-636e/`,raw `results/m2-unified-636e-20261005/`; no new admission/execution yet. Pin now retains its image-independent compiler rule table and publishes that default input; two path tests pass. This orchestration repair changes measured compiled/admitted/running0/0/0. Preceding frozen I/R rounds stay separate; completed evidence compressed.
<!-- UNIFIED_ROUND_END -->
