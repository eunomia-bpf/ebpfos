# BusyBox end-to-end measurement

**Canonical cohort:** 981 executed functions /105,863 events; committed Linux `9acfc86b3`, LLVM18.1.3. [Table](canonical-executed.tsv),[inputs](canonical.json): `/workspaces/canonical/20261005-9acfc86b3/` retains matching image/IR/map/BTF/config,compiler table,encoder dependencies and lossless four-vCPU KVM trace. Current L1 fault/lease/aggregate-return/context support;9,517 native VARs. Previous1,008/990 and old999 cohorts remain historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 20/990 (completed frozen round, compiler `d3d7c33a`, kernel636e).**

763 compiled/21 admitted,loaded and bound together;20 exercised /4,606 compiled calls /zero fallbacks. tracefs_d_revalidate uncalled and excluded. BusyBox stdout identical,divergence-1;call share unmeasured. This is not a composed result on the new981 pin.

| First stage (completed990 round) | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 719 | native permission244; container offset119; instruction at log end117; scalar dereference71 |
| codegen | 144 | invalid inline-asm register/token39; call argument limit37 |
| entry | 69 | nonstruct pointer result26; native BTF absent18; argument count15 |
| extract | 11 | unavailable native import11 |
| lower | 3 | invalid no_cfi record3 |
| resolve | 23 | extern BTF type mismatch21; missing extern VAR2 |
| workload | 1 | binding not exercised1 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 25 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 10 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 8 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |

Round d3d7c33a:previous headline791 compiled/21 admitted/18 running on1,062 roots →763/21/20 on990. Common988 roots gain clean kernfs_active/reusable_anon_vma,no clean loss. Cohort/native image/recipe differ;no isolated compiler gain.

New9ac pin reload of all763 final objects:22 admitted/24 BTF-resolution/717 verifier-load,complete four-vCPU/3GiB KVM,QEMU0. Resolution:21 prototype mismatches/two missing VARs/one missing FUNC. Native permission232/container114/instruction at end111/scalar65. Fault-name failures0. Same objects:compiled763→763/admitted21→22;choose_new_asid clears aggregate-return rejection. New-pin composition unmeasured.

New981 projection selects981/990,excludes9,missing0:755 emitted/21 admitted;load710/codegen143/entry69/resolve24/extract11/lower3/substitution21. Permission231;hubs spinlock23/kmemcache9/irqsave6. Projection is not a matching-source rebuild;full names/outcomes retained.

Unchanged791-object R control on9ac:22 admitted/three resolve/766 verifier-load vs21/three/767 on09ec;compiled delta0,admitted+1,choose_new_asid gained. No new running count inferred.

Resume orchestration retains all764 completed rows byte-for-byte and builds226 unfinished roots with the frozen recipe;actual full stock/composed guests pass. No removed Python restored/copied/called(0/82);no source/IR parsing. Default input tests:2 pass.

Raw `results/m2-unified-636e-20261005.tar.gz` and `results/m2-repin-9acf-20261005.tar.gz`;images/IR and actual composed native inputs on PVC. Completed unit bitcode/Kbuild/guest copies retired,final objects compressed. Next:matching981 run with current C++ proof landings. Arena compat isolates,not verifies. [Handoff](REPIN.md),[history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->
