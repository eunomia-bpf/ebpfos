# BusyBox end-to-end measurement

**Canonical cohort:** 992 executed functions /106,859 events; committed Linux `c850dcfc0`, LLVM18.1.3. [Table](canonical-executed.tsv),[inputs](canonical.json): `/workspaces/canonical/20261006-c850dcfc0/` retains matching image/IR/map/ELF/BTF/config and lossless four-vCPU/2GiB trace. Current L1 fault/lease/context/two-register results. Previous1,017/981/1,008/990/999 cohorts are historical.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 21/990 (latest completed round, compiler1b1817c1, kernel636e).**

764 compiled/23 admitted,loaded and bound together;21 clean exercised /5,242 compiled calls /zero fallbacks. BusyBox stdout identical,divergence-1;two uncalled bindings excluded. Call share unmeasured. New992-pin composition is pending;stock acceptance is not running.

| First stage (current992 projection) | Functions | Leading failure classes |
| --- | ---: | --- |
| load | 712 | native permission232; container111; instruction at log end110; scalar65; old kernel BTF ID not FUNC38 |
| codegen | 143 | invalid inline-asm register/token39; call arguments37; BPF stack22 |
| entry | 68 | nonstruct pointer result26; native BTF absent17; argument count15 |
| resolve | 24 | extern prototype mismatch21; missing VAR2; missing FUNC1 |
| extract | 11 | unavailable native import11 |
| lower | 3 | invalid no_cfi record3 |
| pending build | 10 | absent from retained source990 table |
| pending substitution | 21 | admitted;new BusyBox composition unmeasured |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 23 | native_kfunc_permission |
| acpi_thermal_zone_device_hot | 12 | extern_btf_type_mismatch |
| kmem_cache_alloc_noprof | 9 | native_kfunc_permission |
| _raw_spin_lock_irqsave | 6 | native_kfunc_permission |

c850 round,d3d7c33a unchanged source990 control:763 compiled/22 admitted/24 BTF-resolution/717 verifier-load. All763 cases complete,QEMU0/no console recovery;missing fault0. Projection selects982/990,excludes8,missing10:757 emitted/21 admitted. Projection is not a matching-source rebuild. Frozen numeric BTF-ID failures remain actual failures.

Paired identical763 objects versus9ac image:763→763 compiled,22→22 admitted;49 first outcomes change,zero pending comparisons. Composition change unmeasured;latest completed running remains21. Previous a40224 admissions used R's different764-object recipe,not this control;do not attribute24→22 to the kernel.

Latest completed990 oracle first stages:load739/codegen144/entry69/extract11/lower2/resolve2/workload2. Paired completed d3d→1b recipe on identical native image:763→764 compiled,21→23 admitted,20→21 clean running;no isolated pass credit.

Pin worker now detaches from the tool session and retains actual phase PIDs/exits;native and measure both0. Failure/resume check records exit7 then0,skips completed phase. Earlier full1,017 build disappeared while queued:no exit marker,cause unestablished,no new function or guest evidence;raw `results/m2-unified-a402-20261006.tar.gz`,unused own build removed. R's old764 archive is unavailable;retained M2 control used explicitly.

Raw `results/m2-repin-c850-20261006.tar.gz`;12 asset hashes and992 exact rows verified. All builds/LTO replay hold shared kernel-build.lock,jobs2;all KVM guests hold shared kvm.lock,four-vCPU/2GiB. One active M2 kernel build;completed guest/object copies retired. Removed-generator snapshot0/82,no deleted Python restored/copied/called;Python orchestration/reports only. Arena compat isolates,not verifies.

[Handoff](REPIN.md) tells R/I/S/P/U/Q/V/LK the new persistent path. Next:current C++ matching992 rebuild and all-admissions composition. [History](../../docs/history/m2-busybox-unified-rounds.md).
Active matching992 round4b8b168e:18 tools prepared,974 native signatures/18 absent BTF;native authority converged first try,build active(two BPF workers),admission/composition pending. Variant `/workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/` retains image/ELF/BTF/config/map. Native final-link replay matches System.map with wrapper threads4;initial LTO had17 threads before the fix. Raw `results/m2-unified-c850-20261006/`.
<!-- UNIFIED_ROUND_END -->
