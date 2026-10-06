# BusyBox end-to-end measurement

**Canonical cohort:** 1,017 executed functions /106,409 events; committed Linux `a40256544`, LLVM18.1.3. [Table](canonical-executed.tsv),[inputs](canonical.json): `/workspaces/canonical/20261005-a40256544/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Built Oct5, traced Oct6; current L1 fault/lease/context/two-register results. Previous981/1,008/990/999 cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 21/990 (latest completed frozen round, compiler `1b1817c1`, kernel636e).**

764 compiled/23 admitted,loaded and bound together;21 clean exercised /5,242 compiled calls /zero fallbacks. is_mergeable_anon_vma and tracefs_d_revalidate uncalled,excluded. BusyBox stdout identical,divergence-1;call share unmeasured. New1,017-pin composition is pending.

| First stage (completed990 round) | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 739 | native permission244; container offset119; instruction at log end118; scalar dereference71 |
| codegen | 144 | invalid inline-asm register/token39; call argument limit38; BPF stack21 |
| entry | 69 | nonstruct pointer result26; native BTF absent18; argument count15 |
| extract | 11 | unavailable native import11 |
| lower | 2 | invalid no_cfi record2 |
| resolve | 2 | missing extern VAR2 |
| workload | 2 | binding not exercised2 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 25 | native_kfunc_permission |
| kmem_cache_alloc_noprof | 11 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 8 | native_kfunc_permission |
| __static_call_return | 5 | unavailable_native_import |

Round1b1817c1 versus d3d7c33a,same990 cohort/identical native image:763→764 compiled(+alloc_pid),21→23 admitted,20→21 clean running. Clean can_vma_merge_left/right gained;is_mergeable_anon_vma became uncalled. Recipe bundle differs;no isolated pass credit.

Newa402 stock control,all764 unchanged real-entry objects:24 admitted/three BTF-resolution/737 verifier-load;four-vCPU/2GiB KVM under shared flock,QEMU0/all cases complete. Resolution:__end_rodata/__per_cpu_start VARs,pcpu_block_refresh_hint FUNC. Permission232/container114/instruction at end112/scalar65;kernel BTF ID not FUNC39. Missing fault0. Earlier3GiB reload matches every first outcome;memory change delta0 compiled/0 admitted,composition unmeasured.

Current1,017 projection selects986/990,excludes4,missing31:761 emitted/23 admitted;load735/codegen143/entry69/resolve3/extract11/lower2/pending build31/pending substitution23. Permission231;hubs spinlock23/kmemcache10/irqsave6/static-call5. Projection is not a matching-source rebuild;new-cohort running unmeasured.

Reporter now includes prototype-incompatibility import hubs:replaying old frozen failures recovers21 affected roots(acpi hot12/bad permission4/bad ACL3/anon setattr1/bad getattr1),metric delta0/0/0. 55 report tests pass. No removed Python restored/copied/called(0/82 snapshot);no source/IR parsing.

All M2 KVM launchers serialize on shared kvm.lock at≤2GiB;native build/LTO replay serialize on kernel-build.lock,make jobs1–4. Actual bounded reload verifies the KVM change;native lock changes have not rebuilt this pin. Earlier build/feature/stock guests predate these rules.

Raw `results/m2-repin-a402-20261006.tar.gz` (including recovered Oct5 data/logs);large image/IR on PVC,completed guest/object copies retired. [Handoff](REPIN.md) tells R/I/S/P/U/Q/V/LK the new path. Next:matching1,017 rebuild and all-admissions composition with current C++ landings. Arena compat isolates,not verifies. [History](../../docs/history/m2-busybox-unified-rounds.md).
Preparation080f2d11 now succeeds after retaining its committed parameter_debug.h and btf_storage_types.h;both initial missing-header failures retained. Two pin tests pass. Matching1,017 full round is active at `results/m2-unified-a402-20261006/`,waiting on shared extraction/build lock;new compiled/admitted/running unmeasured.

<!-- UNIFIED_ROUND_END -->
